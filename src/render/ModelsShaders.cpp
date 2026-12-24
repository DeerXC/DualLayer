// ModelsShaders.cpp - every shader of Models in one place: which file, which entry point, which stage; made at Init
// and again by F5 (ReloadShaders).
#include "render/ModelsInternal.h"

#include <cstddef>
#include <utility>

using Microsoft::WRL::ComPtr;

namespace dl
{

namespace
{

/// One entry point compiled and made into a shader object; `out` stays empty when either fails (the log says why).
bool MakeVertexShader(ID3D11Device* device, const char* path, const char* entry, ComPtr<ID3D11VertexShader>& out,
                      ComPtr<ID3DBlob>* keepBlob = nullptr)
{
    ComPtr<ID3DBlob> blob;
    if (!CompileShader(path, entry, "vs_5_0", blob, "Models"))
    {
        return false;
    }
    if (FAILED(device->CreateVertexShader(blob->GetBufferPointer(), blob->GetBufferSize(), nullptr, &out)))
    {
        DL_LOG_ERROR("Models", "creating the vertex shader %s of %s failed", entry, path);
        return false;
    }
    if (keepBlob != nullptr)
    {
        *keepBlob = blob; // the input layout is checked against the input of the vertex shader
    }
    return true;
}

bool MakePixelShader(ID3D11Device* device, const char* path, const char* entry, ComPtr<ID3D11PixelShader>& out)
{
    ComPtr<ID3DBlob> blob;
    if (!CompileShader(path, entry, "ps_5_0", blob, "Models"))
    {
        return false;
    }
    if (FAILED(device->CreatePixelShader(blob->GetBufferPointer(), blob->GetBufferSize(), nullptr, &out)))
    {
        DL_LOG_ERROR("Models", "creating the pixel shader %s of %s failed", entry, path);
        return false;
    }
    return true;
}

bool MakeComputeShader(ID3D11Device* device, const char* path, const char* entry, ComPtr<ID3D11ComputeShader>& out)
{
    ComPtr<ID3DBlob> blob;
    if (!CompileShader(path, entry, "cs_5_0", blob, "Models"))
    {
        return false;
    }
    if (FAILED(device->CreateComputeShader(blob->GetBufferPointer(), blob->GetBufferSize(), nullptr, &out)))
    {
        DL_LOG_ERROR("Models", "creating the compute shader %s of %s failed", entry, path);
        return false;
    }
    return true;
}

} // namespace

bool Models::BuildShaders(ShaderSet& out) const
{
    // each one on its own, so that the log names every shader that fails, not only the first
    bool ok = true;
    ComPtr<ID3DBlob> sceneBlob;
    ComPtr<ID3DBlob> batchBlob;
    ok &= MakeVertexShader(m_device.Get(), kModelsShaderPath, "VSMain", out.sceneVS, &sceneBlob);
    ok &= MakePixelShader(m_device.Get(), kModelsShaderPath, "PSMain", out.scenePS);
    ok &= MakeVertexShader(m_device.Get(), kModelsShaderPath, "VSBatched", out.batchVS, &batchBlob);
    ComPtr<ID3DBlob> plantBlob;
    ok &= MakeVertexShader(m_device.Get(), kModelsShaderPath, "VSPlant", out.plantVS, &plantBlob);
    ok &= MakePixelShader(m_device.Get(), kModelsShaderPath, "PSPlant", out.plantPS);
    ok &= MakePixelShader(m_device.Get(), kModelsShaderPath, "PSPlantNear", out.plantNearPS);
    ok &= MakePixelShader(m_device.Get(), kModelsShaderPath, "PSLeaf", out.leafPS);
    ok &= MakePixelShader(m_device.Get(), kModelsShaderPath, "PSLeafShadow", out.leafShadowPS);
    ComPtr<ID3DBlob> grassBlob;
    ok &= MakeVertexShader(m_device.Get(), kModelsShaderPath, "VSGrass", out.grassVS, &grassBlob);
    ok &= MakePixelShader(m_device.Get(), kModelsShaderPath, "PSGrass", out.grassPS);
    ok &= MakePixelShader(m_device.Get(), kModelsShaderPath, "PSSky", out.skyPS);
    ok &= MakePixelShader(m_device.Get(), kModelsShaderPath, "PSSkyMap", out.skyMapPS);
    ok &= MakePixelShader(m_device.Get(), kModelsShaderPath, "PSWetGround", out.wetGroundPS);
    ok &= MakeVertexShader(m_device.Get(), kRippleShaderPath, "VSMain", out.fullScreenVS);
    ok &= MakePixelShader(m_device.Get(), kRippleShaderPath, "PSMain", out.ripplePS);
    ok &= MakePixelShader(m_device.Get(), kRippleShaderPath, "MaskPS", out.rippleMaskPS);
    ok &= MakePixelShader(m_device.Get(), kPostShaderPath, "PSGrade", out.gradePS);
    ok &= MakePixelShader(m_device.Get(), kPostShaderPath, "PSBloomPrefilter", out.bloomPrefilterPS);
    ok &= MakePixelShader(m_device.Get(), kPostShaderPath, "PSBloomDown", out.bloomDownPS);
    ok &= MakePixelShader(m_device.Get(), kPostShaderPath, "PSBloomUp", out.bloomUpPS);
    ok &= MakePixelShader(m_device.Get(), kPostShaderPath, "PSNearestDepth", out.nearestDepthPS);
    ok &= MakePixelShader(m_device.Get(), kPostShaderPath, "PSResolveColour", out.resolveColourPS);
    ok &= MakeVertexShader(m_device.Get(), kRainDropsShaderPath, "VSMain", out.dropsVS);
    ok &= MakePixelShader(m_device.Get(), kRainDropsShaderPath, "PSMain", out.dropsPS);
    ok &= MakeVertexShader(m_device.Get(), kRainDropsShaderPath, "VSSplash", out.splashVS);
    ok &= MakePixelShader(m_device.Get(), kRainDropsShaderPath, "PSSplash", out.splashPS);
    ComPtr<ID3DBlob> texturedBlob;
    ok &= MakeVertexShader(m_device.Get(), kModelsShaderPath, "VSTextured", out.texturedVS, &texturedBlob);
    ok &= MakePixelShader(m_device.Get(), kModelsShaderPath, "PSTextured", out.texturedPS);
    ok &= MakePixelShader(m_device.Get(), kModelsShaderPath, "PSCutoutShadow", out.cutoutShadowPS);
    ok &= MakePixelShader(m_device.Get(), kModelsShaderPath, "PSCharacter", out.characterPS);
    ComPtr<ID3DBlob> skinnedBlob;
    ok &= MakeVertexShader(m_device.Get(), kModelsShaderPath, "VSSkinned", out.skinnedVS, &skinnedBlob);
    ok &= MakeVertexShader(m_device.Get(), kModelsShaderPath, "VSOutline", out.outlineVS); // its input is VSSkinned's
    ok &= MakeVertexShader(m_device.Get(), kModelsShaderPath, "VSThroughHair", out.throughHairVS);         // the same
    ok &= MakePixelShader(m_device.Get(), kModelsShaderPath, "PSOutline", out.outlinePS);
    ok &= MakePixelShader(m_device.Get(), kSeaEnergyShaderPath, "PSStep", out.seaStepPS);

    // a vertex is MeshVertex: a position (12 bytes), then a normal (12 bytes)
    const D3D11_INPUT_ELEMENT_DESC layout[] = {
        {"POSITION", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(MeshVertex, position), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"NORMAL", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(MeshVertex, normal), D3D11_INPUT_PER_VERTEX_DATA, 0},
    };
    // a baked vertex is BatchVertex: position (12 bytes), normal (12), colour (16), parameters (16), the colour and glow
    // of B (16), the place in the occlusion map (8)
    const D3D11_INPUT_ELEMENT_DESC batchLayout[] = {
        {"POSITION", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(BatchVertex, position), D3D11_INPUT_PER_VERTEX_DATA,
         0},
        {"NORMAL", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(BatchVertex, normal), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"COLOR", 0, DXGI_FORMAT_R32G32B32A32_FLOAT, 0, offsetof(BatchVertex, color), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"TEXCOORD", 0, DXGI_FORMAT_R32G32B32A32_FLOAT, 0, offsetof(BatchVertex, params), D3D11_INPUT_PER_VERTEX_DATA,
         0},
        {"COLOR", 1, DXGI_FORMAT_R32G32B32A32_FLOAT, 0, offsetof(BatchVertex, colorB), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"TEXCOORD", 1, DXGI_FORMAT_R32G32_FLOAT, 0, offsetof(BatchVertex, uv), D3D11_INPUT_PER_VERTEX_DATA, 0},
    };
    // a plant takes two streams: slot 0 the corners of the prototype (PlantVertex), slot 1 the row of the plant (PlantInstance), which
    // moves on once an instance (the step rate 1), so every corner of one copy reads the same row
    const D3D11_INPUT_ELEMENT_DESC plantLayout[] = {
        {"POSITION", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(PlantVertex, position), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"NORMAL", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(PlantVertex, normal), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"TEXCOORD", 0, DXGI_FORMAT_R32G32_FLOAT, 0, offsetof(PlantVertex, picture), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"TEXCOORD", 1, DXGI_FORMAT_R32G32_FLOAT, 0, offsetof(PlantVertex, sky), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"PLACE", 0, DXGI_FORMAT_R32G32B32A32_FLOAT, 1, offsetof(PlantInstance, place), D3D11_INPUT_PER_INSTANCE_DATA, 1},
        {"GREEN", 0, DXGI_FORMAT_R32G32B32A32_FLOAT, 1, offsetof(PlantInstance, greenA), D3D11_INPUT_PER_INSTANCE_DATA, 1},
        {"GREEN", 1, DXGI_FORMAT_R32G32B32A32_FLOAT, 1, offsetof(PlantInstance, greenB), D3D11_INPUT_PER_INSTANCE_DATA, 1},
        {"PETAL", 0, DXGI_FORMAT_R32G32B32_FLOAT, 1, offsetof(PlantInstance, petalA), D3D11_INPUT_PER_INSTANCE_DATA, 1},
        {"PETAL", 1, DXGI_FORMAT_R32G32B32_FLOAT, 1, offsetof(PlantInstance, petalB), D3D11_INPUT_PER_INSTANCE_DATA, 1},
    };
    // the grass has no corners of its own: one stream, a row a tuft (GrassTuft), its small numbers in bytes that arrive as -1 .. 1 and 0 .. 1
    const D3D11_INPUT_ELEMENT_DESC grassLayout[] = {
        {"FOOT", 0, DXGI_FORMAT_R32G32B32A32_FLOAT, 0, offsetof(GrassTuft, foot), D3D11_INPUT_PER_INSTANCE_DATA, 1},
        {"NORMAL", 0, DXGI_FORMAT_R8G8B8A8_SNORM, 0, offsetof(GrassTuft, normal), D3D11_INPUT_PER_INSTANCE_DATA, 1},
        {"SHAPE", 0, DXGI_FORMAT_R8G8B8A8_UNORM, 0, offsetof(GrassTuft, facing), D3D11_INPUT_PER_INSTANCE_DATA, 1},
        {"SEED", 0, DXGI_FORMAT_R32_UINT, 0, offsetof(GrassTuft, seed), D3D11_INPUT_PER_INSTANCE_DATA, 1},
    };
    // a textured vertex is TexturedVertex: position (12 bytes), normal (12), the place in the texture (8)
    const D3D11_INPUT_ELEMENT_DESC texturedLayout[] = {
        {"POSITION", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(TexturedVertex, position), D3D11_INPUT_PER_VERTEX_DATA,
         0},
        {"NORMAL", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(TexturedVertex, normal), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"TEXCOORD", 0, DXGI_FORMAT_R32G32_FLOAT, 0, offsetof(TexturedVertex, uv), D3D11_INPUT_PER_VERTEX_DATA, 0},
    };
    // a skinned vertex is SkinnedVertex: a position and a normal, a tangent (xyz and the side of the texture's up), the
    // place in the texture, then four joints (bytes, read as whole numbers) and their four weights (bytes, read as 0 ..
    // 1: UNORM divides by 255, and the cooker makes them sum to 255)
    const D3D11_INPUT_ELEMENT_DESC skinnedLayout[] = {
        {"POSITION", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(SkinnedVertex, position), D3D11_INPUT_PER_VERTEX_DATA,
         0},
        {"NORMAL", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(SkinnedVertex, normal), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"TANGENT", 0, DXGI_FORMAT_R32G32B32A32_FLOAT, 0, offsetof(SkinnedVertex, tangent), D3D11_INPUT_PER_VERTEX_DATA,
         0},
        {"TEXCOORD", 0, DXGI_FORMAT_R32G32_FLOAT, 0, offsetof(SkinnedVertex, uv), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"BLENDINDICES", 0, DXGI_FORMAT_R8G8B8A8_UINT, 0, offsetof(SkinnedVertex, joints), D3D11_INPUT_PER_VERTEX_DATA,
         0},
        {"BLENDWEIGHT", 0, DXGI_FORMAT_R8G8B8A8_UNORM, 0, offsetof(SkinnedVertex, weights), D3D11_INPUT_PER_VERTEX_DATA,
         0},
    };
    if (skinnedBlob && FAILED(m_device->CreateInputLayout(skinnedLayout, ARRAYSIZE(skinnedLayout),
                                                          skinnedBlob->GetBufferPointer(), skinnedBlob->GetBufferSize(),
                                                          &out.skinnedLayout)))
    {
        DL_LOG_ERROR("Models", "CreateInputLayout failed: the vertex of VSSkinned and SkinnedVertex do not match");
        ok = false;
    }
    if (texturedBlob && FAILED(m_device->CreateInputLayout(texturedLayout, ARRAYSIZE(texturedLayout),
                                                           texturedBlob->GetBufferPointer(),
                                                           texturedBlob->GetBufferSize(), &out.texturedLayout)))
    {
        DL_LOG_ERROR("Models", "CreateInputLayout failed: the vertex of VSTextured and TexturedVertex do not match");
        ok = false;
    }
    if (plantBlob && FAILED(m_device->CreateInputLayout(plantLayout, ARRAYSIZE(plantLayout), plantBlob->GetBufferPointer(),
                                                        plantBlob->GetBufferSize(), &out.plantLayout)))
    {
        DL_LOG_ERROR("Models", "CreateInputLayout failed: the input of VSPlant and PlantVertex, PlantInstance do not match");
        ok = false;
    }
    if (grassBlob && FAILED(m_device->CreateInputLayout(grassLayout, ARRAYSIZE(grassLayout), grassBlob->GetBufferPointer(), grassBlob->GetBufferSize(),
                                                        &out.grassLayout)))
    {
        DL_LOG_ERROR("Models", "CreateInputLayout failed: the input of VSGrass and GrassTuft do not match");
        ok = false;
    }
    if (sceneBlob && FAILED(m_device->CreateInputLayout(layout, ARRAYSIZE(layout), sceneBlob->GetBufferPointer(),
                                                        sceneBlob->GetBufferSize(), &out.sceneLayout)))
    {
        DL_LOG_ERROR("Models", "CreateInputLayout failed: the vertex of VSMain and MeshVertex do not match");
        ok = false;
    }
    if (batchBlob && FAILED(m_device->CreateInputLayout(batchLayout, ARRAYSIZE(batchLayout),
                                                        batchBlob->GetBufferPointer(), batchBlob->GetBufferSize(),
                                                        &out.batchLayout)))
    {
        DL_LOG_ERROR("Models", "CreateInputLayout failed: the vertex of VSBatched and BatchVertex do not match");
        ok = false;
    }
    return ok;
}

void Models::UseShaders(ShaderSet& set)
{
    m_vertexShader = std::move(set.sceneVS);
    m_pixelShader = std::move(set.scenePS);
    m_inputLayout = std::move(set.sceneLayout);
    m_batchVertexShader = std::move(set.batchVS);
    m_batchLayout = std::move(set.batchLayout);
    m_plantVertexShader = std::move(set.plantVS);
    m_plantLayout = std::move(set.plantLayout);
    m_plantPixelShader = std::move(set.plantPS);
    m_plantNearPixelShader = std::move(set.plantNearPS);
    m_leafPixelShader = std::move(set.leafPS);
    m_leafShadowShader = std::move(set.leafShadowPS);
    m_grassVertexShader = std::move(set.grassVS);
    m_grassLayout = std::move(set.grassLayout);
    m_grassPixelShader = std::move(set.grassPS);
    m_skyPixelShader = std::move(set.skyPS);
    m_skyMapShader = std::move(set.skyMapPS);
    m_wetGroundShader = std::move(set.wetGroundPS);
    m_rippleVertexShader = std::move(set.fullScreenVS);
    m_ripplePixelShader = std::move(set.ripplePS);
    m_rippleMaskShader = std::move(set.rippleMaskPS);
    m_gradePixelShader = std::move(set.gradePS);
    m_bloomPrefilterShader = std::move(set.bloomPrefilterPS);
    m_bloomDownShader = std::move(set.bloomDownPS);
    m_bloomUpShader = std::move(set.bloomUpPS);
    m_nearestDepthShader = std::move(set.nearestDepthPS);
    m_resolveColourShader = std::move(set.resolveColourPS);
    m_rainDropVertexShader = std::move(set.dropsVS);
    m_rainDropPixelShader = std::move(set.dropsPS);
    m_splashVertexShader = std::move(set.splashVS);
    m_splashPixelShader = std::move(set.splashPS);
    m_texturedVertexShader = std::move(set.texturedVS);
    m_texturedLayout = std::move(set.texturedLayout);
    m_texturedPixelShader = std::move(set.texturedPS);
    m_cutoutShadowShader = std::move(set.cutoutShadowPS);
    m_characterPixelShader = std::move(set.characterPS);
    m_skinnedVertexShader = std::move(set.skinnedVS);
    m_skinnedLayout = std::move(set.skinnedLayout);
    m_outlineVertexShader = std::move(set.outlineVS);
    m_throughHairVertexShader = std::move(set.throughHairVS);
    m_outlinePixelShader = std::move(set.outlinePS);
    m_seaStepShader = std::move(set.seaStepPS);
    SetDebugName(m_vertexShader.Get(), "Models.VS");
    SetDebugName(m_pixelShader.Get(), "Models.PS");
    SetDebugName(m_inputLayout.Get(), "Models.InputLayout");
    SetDebugName(m_batchVertexShader.Get(), "Models.Batch.VS");
    SetDebugName(m_batchLayout.Get(), "Models.Batch.InputLayout");
    SetDebugName(m_plantVertexShader.Get(), "Models.Plants.VS");
    SetDebugName(m_plantLayout.Get(), "Models.Plants.InputLayout");
    SetDebugName(m_plantPixelShader.Get(), "Models.Plants.PS");
    SetDebugName(m_plantNearPixelShader.Get(), "Models.Plants.Near.PS");
    SetDebugName(m_leafPixelShader.Get(), "Models.Plants.Leaf.PS");
    SetDebugName(m_leafShadowShader.Get(), "Models.Plants.LeafShadow.PS");
    SetDebugName(m_grassVertexShader.Get(), "Models.Grass.VS");
    SetDebugName(m_grassLayout.Get(), "Models.Grass.InputLayout");
    SetDebugName(m_grassPixelShader.Get(), "Models.Grass.PS");
    SetDebugName(m_skyPixelShader.Get(), "Models.Sky.PS");
    SetDebugName(m_skyMapShader.Get(), "Models.SkyMap.PS");
    SetDebugName(m_wetGroundShader.Get(), "Models.WetGround.PS");
    SetDebugName(m_rippleVertexShader.Get(), "Models.Ripple.VS");
    SetDebugName(m_ripplePixelShader.Get(), "Models.Ripple.PS");
    SetDebugName(m_rippleMaskShader.Get(), "Models.Ripple.Mask");
    SetDebugName(m_gradePixelShader.Get(), "Models.Post.Grade.PS");
    SetDebugName(m_bloomPrefilterShader.Get(), "Models.Post.Bloom.Prefilter.PS");
    SetDebugName(m_bloomDownShader.Get(), "Models.Post.Bloom.Down.PS");
    SetDebugName(m_bloomUpShader.Get(), "Models.Post.Bloom.Up.PS");
    SetDebugName(m_nearestDepthShader.Get(), "Models.NearestDepth.PS");
    SetDebugName(m_resolveColourShader.Get(), "Models.ResolveColour.PS");
    SetDebugName(m_rainDropVertexShader.Get(), "Models.Rain.Drops.VS");
    SetDebugName(m_rainDropPixelShader.Get(), "Models.Rain.Drops.PS");
    SetDebugName(m_splashVertexShader.Get(), "Models.Rain.Splash.VS");
    SetDebugName(m_splashPixelShader.Get(), "Models.Rain.Splash.PS");
    SetDebugName(m_texturedVertexShader.Get(), "Models.Textured.VS");
    SetDebugName(m_texturedLayout.Get(), "Models.Textured.InputLayout");
    SetDebugName(m_texturedPixelShader.Get(), "Models.Textured.PS");
    SetDebugName(m_cutoutShadowShader.Get(), "Models.Textured.CutoutShadow.PS");
    SetDebugName(m_characterPixelShader.Get(), "Models.Character.PS");
    SetDebugName(m_skinnedVertexShader.Get(), "Models.Skinned.VS");
    SetDebugName(m_skinnedLayout.Get(), "Models.Skinned.InputLayout");
    SetDebugName(m_outlineVertexShader.Get(), "Models.Outline.VS");
    SetDebugName(m_throughHairVertexShader.Get(), "Models.ThroughHair.VS");
    SetDebugName(m_outlinePixelShader.Get(), "Models.Outline.PS");
    SetDebugName(m_seaStepShader.Get(), "Models.SeaGlow.Step.PS");
}

bool Models::ReloadShaders()
{
    if (!m_device)
    {
        return false;
    }
    // all or nothing: a half-new set (a new vertex shader with an old pixel shader) could disagree on what passes
    // between them, so one error keeps every old shader
    ShaderSet set;
    if (!BuildShaders(set))
    {
        DL_LOG_WARN("Models", "F5: a shader did not compile; the old shaders stay (the error is above)");
        return false;
    }
    UseShaders(set);
    DL_LOG_INFO("Models", "F5: the shaders are read again");
    return true;
}

} // namespace dl
