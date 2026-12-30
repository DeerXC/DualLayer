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

} // namespace

bool Models::BuildShaders(ShaderSet& out) const
{
    // each one on its own, so that the log names every shader that fails, not only the first
    bool ok = true;
    ComPtr<ID3DBlob> sceneBlob;
    ComPtr<ID3DBlob> batchBlob;
    ok &= MakeVertexShader(m_device.Get(), kModelsShaderPath, "VSMain", out.sceneVS, &sceneBlob);
    ok &= MakePixelShader(m_device.Get(), kModelsShaderPath, "PSMain", out.scenePS);
    ok &= MakePixelShader(m_device.Get(), kModelsShaderPath, "PSTownHole", out.townHolePS);
    ok &= MakeVertexShader(m_device.Get(), kModelsShaderPath, "VSBatched", out.batchVS, &batchBlob);
    ComPtr<ID3DBlob> shapeBlob;
    ok &= MakeVertexShader(m_device.Get(), kModelsShaderPath, "VSTownShape", out.shapeVS, &shapeBlob);
    ok &= MakePixelShader(m_device.Get(), kModelsShaderPath, "PSTown", out.townPS);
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
    ok &= MakePixelShader(m_device.Get(), kPostShaderPath, "PSFocusTake", out.focusTakePS);
    ok &= MakePixelShader(m_device.Get(), kPostShaderPath, "PSFocusBlur", out.focusBlurPS);
    ok &= MakePixelShader(m_device.Get(), kPostShaderPath, "PSFocusLay", out.focusLayPS);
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
    // after the storm (16), the place in the occlusion map (8)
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
    // a vertex of the town's shape is ShapeVertex: position (12 bytes), the middle of a boat (8)
    const D3D11_INPUT_ELEMENT_DESC shapeLayout[] = {
        {"POSITION", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(ShapeVertex, position), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"TEXCOORD", 1, DXGI_FORMAT_R32G32_FLOAT, 0, offsetof(ShapeVertex, ride), D3D11_INPUT_PER_VERTEX_DATA, 0},
    };
    // a plant takes two streams: slot 0 the corners of the prototype (PlantVertex), slot 1 the row of the plant (PlantInstance), which
    // moves on once an instance (the step rate 1), so every corner of one copy reads the same row
    const D3D11_INPUT_ELEMENT_DESC plantLayout[] = {
        {"POSITION", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(PlantVertex, position), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"NORMAL", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(PlantVertex, normal), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"TEXCOORD", 0, DXGI_FORMAT_R32G32_FLOAT, 0, offsetof(PlantVertex, picture), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"TEXCOORD", 1, DXGI_FORMAT_R32G32_FLOAT, 0, offsetof(PlantVertex, sky), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"TEXCOORD", 2, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(PlantVertex, middle), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"TEXCOORD", 3, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(PlantVertex, face), D3D11_INPUT_PER_VERTEX_DATA, 0},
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
        {"HULL", 0, DXGI_FORMAT_R32G32B32_FLOAT, 1, 0, D3D11_INPUT_PER_VERTEX_DATA, 0}, // render/OutlineHull.h, a buffer of its own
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
    if (shapeBlob && FAILED(m_device->CreateInputLayout(shapeLayout, ARRAYSIZE(shapeLayout), shapeBlob->GetBufferPointer(),
                                                        shapeBlob->GetBufferSize(), &out.shapeLayout)))
    {
        DL_LOG_ERROR("Models", "CreateInputLayout failed: the vertex of VSTownShape and ShapeVertex do not match");
        ok = false;
    }
    return ok;
}

void Models::UseShaders(ShaderSet& set)
{
    m_shaders = std::move(set);
    SetDebugName(m_shaders.sceneVS.Get(), "Models.VS");
    SetDebugName(m_shaders.scenePS.Get(), "Models.PS");
    SetDebugName(m_shaders.townHolePS.Get(), "Models.TownHole.PS");
    SetDebugName(m_shaders.sceneLayout.Get(), "Models.InputLayout");
    SetDebugName(m_shaders.batchVS.Get(), "Models.Batch.VS");
    SetDebugName(m_shaders.batchLayout.Get(), "Models.Batch.InputLayout");
    SetDebugName(m_shaders.shapeVS.Get(), "Models.Shape.VS");
    SetDebugName(m_shaders.shapeLayout.Get(), "Models.Shape.InputLayout");
    SetDebugName(m_shaders.townPS.Get(), "Models.Town.PS");
    SetDebugName(m_shaders.plantVS.Get(), "Models.Plants.VS");
    SetDebugName(m_shaders.plantLayout.Get(), "Models.Plants.InputLayout");
    SetDebugName(m_shaders.plantPS.Get(), "Models.Plants.PS");
    SetDebugName(m_shaders.plantNearPS.Get(), "Models.Plants.Near.PS");
    SetDebugName(m_shaders.leafPS.Get(), "Models.Plants.Leaf.PS");
    SetDebugName(m_shaders.leafShadowPS.Get(), "Models.Plants.LeafShadow.PS");
    SetDebugName(m_shaders.grassVS.Get(), "Models.Grass.VS");
    SetDebugName(m_shaders.grassLayout.Get(), "Models.Grass.InputLayout");
    SetDebugName(m_shaders.grassPS.Get(), "Models.Grass.PS");
    SetDebugName(m_shaders.skyPS.Get(), "Models.Sky.PS");
    SetDebugName(m_shaders.skyMapPS.Get(), "Models.SkyMap.PS");
    SetDebugName(m_shaders.wetGroundPS.Get(), "Models.WetGround.PS");
    SetDebugName(m_shaders.fullScreenVS.Get(), "Models.Ripple.VS");
    SetDebugName(m_shaders.ripplePS.Get(), "Models.Ripple.PS");
    SetDebugName(m_shaders.rippleMaskPS.Get(), "Models.Ripple.Mask");
    SetDebugName(m_shaders.gradePS.Get(), "Models.Post.Grade.PS");
    SetDebugName(m_shaders.bloomPrefilterPS.Get(), "Models.Post.Bloom.Prefilter.PS");
    SetDebugName(m_shaders.bloomDownPS.Get(), "Models.Post.Bloom.Down.PS");
    SetDebugName(m_shaders.bloomUpPS.Get(), "Models.Post.Bloom.Up.PS");
    SetDebugName(m_shaders.focusTakePS.Get(), "Models.Post.Focus.Take.PS");
    SetDebugName(m_shaders.focusBlurPS.Get(), "Models.Post.Focus.Blur.PS");
    SetDebugName(m_shaders.focusLayPS.Get(), "Models.Post.Focus.Lay.PS");
    SetDebugName(m_shaders.nearestDepthPS.Get(), "Models.NearestDepth.PS");
    SetDebugName(m_shaders.resolveColourPS.Get(), "Models.ResolveColour.PS");
    SetDebugName(m_shaders.dropsVS.Get(), "Models.Rain.Drops.VS");
    SetDebugName(m_shaders.dropsPS.Get(), "Models.Rain.Drops.PS");
    SetDebugName(m_shaders.splashVS.Get(), "Models.Rain.Splash.VS");
    SetDebugName(m_shaders.splashPS.Get(), "Models.Rain.Splash.PS");
    SetDebugName(m_shaders.texturedVS.Get(), "Models.Textured.VS");
    SetDebugName(m_shaders.texturedLayout.Get(), "Models.Textured.InputLayout");
    SetDebugName(m_shaders.texturedPS.Get(), "Models.Textured.PS");
    SetDebugName(m_shaders.cutoutShadowPS.Get(), "Models.Textured.CutoutShadow.PS");
    SetDebugName(m_shaders.characterPS.Get(), "Models.Character.PS");
    SetDebugName(m_shaders.skinnedVS.Get(), "Models.Skinned.VS");
    SetDebugName(m_shaders.skinnedLayout.Get(), "Models.Skinned.InputLayout");
    SetDebugName(m_shaders.outlineVS.Get(), "Models.Outline.VS");
    SetDebugName(m_shaders.throughHairVS.Get(), "Models.ThroughHair.VS");
    SetDebugName(m_shaders.outlinePS.Get(), "Models.Outline.PS");
    SetDebugName(m_shaders.seaStepPS.Get(), "Models.SeaGlow.Step.PS");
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
