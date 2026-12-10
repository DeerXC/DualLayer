// ModelsSkinned.cpp - the skinned models (render/SkinModel.h): their buffers, the joint palette and the pass that draws
// them with their materials, once in the picture and once in the shadow map.
//
// WHY a constant buffer for the joint palette, not a structured buffer: 256 joints of three float4 rows are 12 KB,
// well inside the 64 KB a constant buffer may hold, so the palette needs no shader resource view, is written with the
// same Map / WRITE_DISCARD as every other cbuffer of Models, and is read as a plain array by the vertex shader. A
// structured buffer pays off past about 1300 joints, or to put many characters' palettes in one buffer for instanced
// draws; a handful of people, each drawn on its own, need neither.
#include "render/ModelsInternal.h"

#include <cstring>

using Microsoft::WRL::ComPtr;
using namespace DirectX;

namespace dl
{

namespace
{

/// cbuffer Joints (shaders/models.hlsl): three rows a joint, each a row of the skinning matrix written for column
/// vectors (row_major float3x4), so a joint is the TRANSPOSE of the row-vector Affine with its last column dropped.
constexpr std::size_t kJointRows = 3;
constexpr UINT kJointBufferBytes = static_cast<UINT>(kMaxJoints * kJointRows * sizeof(XMFLOAT4));
static_assert(kJointBufferBytes == 256 * 48, "cbuffer Joints: 256 joints of 48 bytes");
static_assert(kJointBufferBytes <= D3D11_REQ_CONSTANT_BUFFER_ELEMENT_COUNT * 16, "a constant buffer holds 64 KB");

} // namespace

bool Models::CreateSkinResources()
{
    D3D11_BUFFER_DESC cb{};
    cb.Usage = D3D11_USAGE_DYNAMIC;
    cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
    cb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
    cb.ByteWidth = kJointBufferBytes;
    const HRESULT hr = m_device->CreateBuffer(&cb, nullptr, &m_jointBuffer);
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "the joint constant buffer failed (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(m_jointBuffer.Get(), "Models.JointsCB");
    return true;
}

int Models::AddSkinnedModel(const SkinModel& model, const char* name)
{
    if (!m_device || model.vertices.empty() || model.indices.empty() ||
        model.joints.size() > static_cast<std::size_t>(kMaxJoints))
    {
        DL_LOG_ERROR("Models", "the skinned model %s is empty or has too many joints", name);
        return -1;
    }
    GpuSkinned added;
    D3D11_BUFFER_DESC desc{};
    desc.Usage = D3D11_USAGE_IMMUTABLE;
    desc.BindFlags = D3D11_BIND_VERTEX_BUFFER;
    desc.ByteWidth = static_cast<UINT>(model.vertices.size() * sizeof(SkinnedVertex));
    D3D11_SUBRESOURCE_DATA initial{};
    initial.pSysMem = model.vertices.data();
    HRESULT hr = m_device->CreateBuffer(&desc, &initial, &added.vertexBuffer);
    if (SUCCEEDED(hr))
    {
        desc.BindFlags = D3D11_BIND_INDEX_BUFFER;
        desc.ByteWidth = static_cast<UINT>(model.indices.size() * sizeof(std::uint32_t));
        initial.pSysMem = model.indices.data();
        hr = m_device->CreateBuffer(&desc, &initial, &added.indexBuffer);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "the buffers of the skinned model %s failed (0x%08X)", name, static_cast<unsigned>(hr));
        return -1;
    }
    SetDebugName(added.vertexBuffer.Get(), name);
    SetDebugName(added.indexBuffer.Get(), name);
    // its materials join the list of all materials; its parts keep their number there
    std::vector<int> number;
    for (const Material& material : model.materials)
    {
        number.push_back(AddMaterial(material));
    }
    for (SkinPart part : model.parts)
    {
        part.material = number[static_cast<std::size_t>(part.material)]; // the reader checked the range
        added.parts.push_back(part);
    }
    added.skin.assign(model.joints.size(), Affine{}); // at rest
    added.face = model.face;
    m_skinnedModels.push_back(std::move(added));
    return static_cast<int>(m_skinnedModels.size()) - 1;
}

void Models::SetSkinnedPose(int index, const XMFLOAT3& position, float yaw, unsigned layerMask,
                            const std::vector<Affine>& skin)
{
    if (index < 0 || index >= static_cast<int>(m_skinnedModels.size()))
    {
        return;
    }
    GpuSkinned& model = m_skinnedModels[static_cast<std::size_t>(index)];
    model.position = position;
    model.yaw = yaw;
    model.layerMask = layerMask;
    if (skin.size() == model.skin.size())
    {
        model.skin = skin;
    }
}

// Every skinned model of this moment: its palette into cbuffer Joints and its world matrix into cbuffer Object once,
// then one draw a part with the part's material (BindMaterial: the same state as the material models, so a skinned
// cutout part casts the shadow of its cut too).
void Models::DrawSkinnedModels(ID3D11DeviceContext* context, const Picture& picture, bool shadow, int& counter)
{
    if (m_skinnedModels.empty() || !m_skinnedVertexShader || !m_skinnedLayout)
    {
        return;
    }
    context->IASetInputLayout(m_skinnedLayout.Get());
    context->VSSetShader(m_skinnedVertexShader.Get(), nullptr, 0);
    ID3D11Buffer* jointBuffer = m_jointBuffer.Get();
    context->VSSetConstantBuffers(5, 1, &jointBuffer);
    ID3D11Buffer* materialBuffer = m_materialBuffer.Get();
    context->PSSetConstantBuffers(4, 1, &materialBuffer);
    ID3D11SamplerState* sampler = m_colourSampler.Get();
    context->PSSetSamplers(3, 1, &sampler);
    for (const GpuSkinned& model : m_skinnedModels)
    {
        if ((model.layerMask & picture.layerBit) == 0)
        {
            continue;
        }
        D3D11_MAPPED_SUBRESOURCE map{};
        if (FAILED(context->Map(m_jointBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &map)))
        {
            continue;
        }
        // only the joints of the model are written; the rest of the discarded buffer is never read (the reader checked
        // that every vertex names a joint of its model)
        float* rows = static_cast<float*>(map.pData);
        for (const Affine& joint : model.skin)
        {
            for (std::size_t r = 0; r < kJointRows; ++r)
            {
                *rows++ = joint.m[0][r];
                *rows++ = joint.m[1][r];
                *rows++ = joint.m[2][r];
                *rows++ = joint.m[3][r];
            }
        }
        context->Unmap(m_jointBuffer.Get(), 0);
        const XMMATRIX world =
            XMMatrixRotationY(model.yaw) * XMMatrixTranslation(model.position.x, model.position.y, model.position.z);
        // the colour is the texture's (times the factor), not the city's (a = 0), a little shine and no glow: as the
        // material models
        if (!WriteObject(context, world, XMFLOAT4(1.0f, 1.0f, 1.0f, 0.0f), XMFLOAT4(0.0f, 0.15f, 24.0f, 0.0f)))
        {
            continue;
        }
        // the centre of the face's sphere: where the head has taken it (model space), then into the world
        XMFLOAT3 faceCentre(0.0f, 0.0f, 0.0f);
        float posed[3];
        if (FaceCentre(model.face, model.skin, posed))
        {
            XMStoreFloat3(&faceCentre, XMVector3TransformCoord(XMVectorSet(posed[0], posed[1], posed[2], 1.0f), world));
        }
        ID3D11Buffer* vertexBuffer = model.vertexBuffer.Get();
        const UINT stride = sizeof(SkinnedVertex);
        const UINT offset = 0;
        context->IASetVertexBuffers(0, 1, &vertexBuffer, &stride, &offset);
        context->IASetIndexBuffer(model.indexBuffer.Get(), DXGI_FORMAT_R32_UINT, 0);
        for (const SkinPart& part : model.parts)
        {
            if (!BindMaterial(context, static_cast<std::size_t>(part.material), shadow, faceCentre))
            {
                break;
            }
            context->DrawIndexed(part.indexCount, part.firstIndex, 0);
            ++counter;
        }
    }
    RestoreObjectPipeline(context, shadow);
}

} // namespace dl
