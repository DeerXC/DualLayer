// ModelsMaterials.cpp - the models drawn with a material (render/Material.h): their shapes and constant buffer on the
// GPU, the materials and their textures, and the pass that draws them, once in the picture and once in the shadow map.
#include "render/ModelsInternal.h"

#include <cstddef>
#include <cstring>

using Microsoft::WRL::ComPtr;
using namespace DirectX;

namespace dl
{

namespace
{

/// One textured shape into an immutable vertex and index buffer.
bool UploadTextured(ID3D11Device* device, const TexturedMesh& mesh, const char* name, ComPtr<ID3D11Buffer>& vertices,
                    ComPtr<ID3D11Buffer>& indices)
{
    D3D11_BUFFER_DESC desc{};
    desc.Usage = D3D11_USAGE_IMMUTABLE;
    desc.BindFlags = D3D11_BIND_VERTEX_BUFFER;
    desc.ByteWidth = static_cast<UINT>(mesh.vertices.size() * sizeof(TexturedVertex));
    D3D11_SUBRESOURCE_DATA initial{};
    initial.pSysMem = mesh.vertices.data();
    HRESULT hr = device->CreateBuffer(&desc, &initial, &vertices);
    if (SUCCEEDED(hr))
    {
        desc.BindFlags = D3D11_BIND_INDEX_BUFFER;
        desc.ByteWidth = static_cast<UINT>(mesh.indices.size() * sizeof(std::uint32_t));
        initial.pSysMem = mesh.indices.data();
        hr = device->CreateBuffer(&desc, &initial, &indices);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "the buffers of the textured %s failed (0x%08X)", name, static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(vertices.Get(), name);
    SetDebugName(indices.Get(), name);
    return true;
}

} // namespace

bool Models::CreateMaterialResources()
{
    const TexturedMesh shapes[] = {MakeTexturedCube(2.0f), MakeTexturedQuad()}; // in the order of TexturedShape
    static_assert(sizeof(shapes) / sizeof(shapes[0]) == static_cast<std::size_t>(TexturedShape::Count),
                  "one mesh for every TexturedShape");
    static const char* const kNames[] = {"Models.Textured.Cube", "Models.Textured.Quad"};
    for (std::size_t i = 0; i < m_texturedMeshes.size(); ++i)
    {
        GpuMesh& target = m_texturedMeshes[i];
        if (!UploadTextured(m_device.Get(), shapes[i], kNames[i], target.vertexBuffer, target.indexBuffer))
        {
            return false;
        }
        target.indexCount = static_cast<UINT>(shapes[i].indices.size());
    }
    D3D11_BUFFER_DESC cb{};
    cb.Usage = D3D11_USAGE_DYNAMIC;
    cb.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
    cb.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
    cb.ByteWidth = sizeof(MaterialConstants);
    const HRESULT hr = m_device->CreateBuffer(&cb, nullptr, &m_materialBuffer);
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "the material constant buffer failed (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(m_materialBuffer.Get(), "Models.MaterialCB");
    return true;
}

int Models::AddMaterial(const Material& material)
{
    GpuMaterial added;
    added.material = material;
    if (!material.baseColorTexture.empty())
    {
        added.baseColor = m_textures.Get(material.baseColorTexture); // null when the file failed (logged once)
    }
    if (added.baseColor == nullptr)
    {
        added.baseColor = m_textures.White();
    }
    m_materials.push_back(added);
    return static_cast<int>(m_materials.size()) - 1;
}

bool Models::BindMaterial(ID3D11DeviceContext* context, std::size_t index, bool shadow, const FaceFrame& face)
{
    const GpuMaterial& gpu = m_materials[index];
    const Material& material = gpu.material;
    const bool cutout = material.alphaMode == AlphaMode::Cutout;
    // the shadow raster culls nothing already; in the picture a two-sided material culls nothing either
    ID3D11RasterizerState* raster = shadow                 ? m_shadowRaster.Get()
                                    : m_wireframe          ? m_wireState.Get()
                                    : material.doubleSided ? m_noCullState.Get()
                                                           : m_solidState.Get();
    context->RSSetState(raster);
    // the picture: the town's light (PSTextured) or, for a skinned MToon material, a character's (PSCharacter, the face
    // too: it reads cbuffer Toon and the tangent of a skinned vertex, which a material model has not); the shadow pass:
    // depth only, or the cut of a cutout material
    const bool character = gpu.toon;
    ID3D11PixelShader* pixel = shadow      ? (cutout ? m_shaders.cutoutShadowPS.Get() : nullptr)
                               : character ? m_shaders.characterPS.Get()
                                           : m_shaders.texturedPS.Get();
    context->PSSetShader(pixel, nullptr, 0);
    // a cut-out edge in the picture by alpha-to-coverage (DESIGN 12.1, m_coverageBlend); the shadow pass keeps the clip of
    // PSCutoutShadow. A blended material is laid over the picture by its alpha, as water is
    const bool coverage = cutout && !shadow;
    const bool blended = material.alphaMode == AlphaMode::Blend && !shadow;
    ID3D11BlendState* blend = coverage ? m_coverageBlend.Get() : (blended ? m_waterBlend.Get() : m_blendState.Get());
    context->OMSetBlendState(blend, nullptr, 0xffffffff);
    MaterialConstants constants{};
    constants.baseColorFactor = XMFLOAT4(material.baseColorFactor);
    constants.alpha = XMFLOAT4(cutout ? material.alphaCutoff : 0.0f, coverage ? 1.0f : 0.0f, blended ? 1.0f : 0.0f, 0.0f);
    constants.faceSphere = XMFLOAT4(face.centre.x, face.centre.y, face.centre.z, material.shading == Shading::Face ? 1.0f : 0.0f);
    const bool drawnShade = material.shading == Shading::Face && gpu.toon && !gpu.toonValues.maskTexture.empty();
    constants.faceAhead = XMFLOAT4(face.ahead.x, face.ahead.y, face.ahead.z, drawnShade ? 1.0f : 0.0f);
    constants.faceSide = XMFLOAT4(face.side.x, face.side.y, face.side.z, 0.0f);
    D3D11_MAPPED_SUBRESOURCE map{};
    if (FAILED(context->Map(m_materialBuffer.Get(), 0, D3D11_MAP_WRITE_DISCARD, 0, &map)))
    {
        return false;
    }
    std::memcpy(map.pData, &constants, sizeof(constants));
    context->Unmap(m_materialBuffer.Get(), 0);
    ID3D11ShaderResourceView* texture = gpu.bare && gpu.bareColor != nullptr ? gpu.bareColor : gpu.baseColor;
    context->PSSetShaderResources(6, 1, &texture);
    return true;
}

// The models of this moment, material by material: the state of a material (its sides, its shader, its texture, its
// cbuffer) is set once, then every model that wears it is drawn. In the shadow pass an opaque material draws depth only
// (no pixel shader, as the objects do) and a cutout material runs PSCutoutShadow, which throws away the clear texels.
void Models::DrawMaterialModels(ID3D11DeviceContext* context, const Picture& picture, bool shadow, int& counter)
{
    if (m_materialModels.empty() || !m_shaders.texturedVS || !m_shaders.texturedLayout)
    {
        return;
    }
    context->IASetInputLayout(m_shaders.texturedLayout.Get());
    context->VSSetShader(m_shaders.texturedVS.Get(), nullptr, 0);
    ID3D11Buffer* materialBuffer = m_materialBuffer.Get();
    context->PSSetConstantBuffers(4, 1, &materialBuffer);
    ID3D11SamplerState* sampler = m_colourSampler.Get();
    context->PSSetSamplers(3, 1, &sampler);
    for (std::size_t index = 0; index < m_materials.size(); ++index)
    {
        bool bound = false; // the material's state is set at its first model of this moment, not for a material unused
        for (const MaterialModel& model : m_materialModels)
        {
            if (model.material != static_cast<int>(index) || (model.states & picture.stateBit) == 0)
            {
                continue;
            }
            if (!bound)
            {
                if (!BindMaterial(context, index, shadow))
                {
                    break;
                }
                bound = true;
            }
            const std::size_t shape = static_cast<std::size_t>(model.shape);
            if (shape >= m_texturedMeshes.size())
            {
                continue;
            }
            const GpuMesh& mesh = m_texturedMeshes[shape];
            const XMMATRIX world = XMMatrixScaling(model.scale[0], model.scale[1], model.scale[2]) *
                                   XMMatrixRotationY(model.yaw) *
                                   XMMatrixTranslation(model.position[0], model.position[1], model.position[2]);
            // the colour is the texture's (times the factor in cbuffer Material): white here, not the city (a = 0), a
            // little shine and no glow
            if (!WriteObject(context, world, XMFLOAT4(1.0f, 1.0f, 1.0f, 0.0f), XMFLOAT4(0.0f, 0.15f, 24.0f, 0.0f)))
            {
                continue;
            }
            ID3D11Buffer* vertexBuffer = mesh.vertexBuffer.Get();
            const UINT stride = sizeof(TexturedVertex);
            const UINT offset = 0;
            context->IASetVertexBuffers(0, 1, &vertexBuffer, &stride, &offset);
            context->IASetIndexBuffer(mesh.indexBuffer.Get(), DXGI_FORMAT_R32_UINT, 0);
            context->DrawIndexed(mesh.indexCount, 0, 0);
            ++counter;
        }
    }
    RestoreObjectPipeline(context, shadow);
}

void Models::RestoreObjectPipeline(ID3D11DeviceContext* context, bool shadow)
{
    // the passes after this one expect the pipeline of the objects (BindScenePipeline); the shadow pass has no pixel
    // shader and its own raster
    context->IASetInputLayout(m_shaders.sceneLayout.Get());
    context->VSSetShader(m_shaders.sceneVS.Get(), nullptr, 0);
    context->PSSetShader(shadow ? nullptr : m_shaders.scenePS.Get(), nullptr, 0);
    context->RSSetState(shadow ? m_shadowRaster.Get() : (m_wireframe ? m_wireState.Get() : m_solidState.Get()));
    context->OMSetBlendState(m_blendState.Get(), nullptr, 0xffffffff);
}

} // namespace dl
