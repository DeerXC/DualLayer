// ModelsGpu.h - what Models keeps on the GPU, as plain records: the shaders, the pictures drawn into, the meshes, plants, grass, materials
//               and skinned models. They hold and own; every function that fills or draws them is in Models (render/Models.h) and its files.
// Owned by: Models alone. A ComPtr releases its object with the record; a raw pointer borrows from the texture cache.
#pragma once

#include "render/Material.h"
#include "render/MeshData.h"
#include "render/OutlineHull.h"
#include "render/ShadowMath.h"
#include "render/ShadowShape.h"
#include "render/SkinModel.h"
#include "render/SlimThings.h"
#include "render/StaticBatch.h"
#include "scene/SceneData.h"
#include "scene/Scenery.h"

#include <DirectXMath.h>
#include <d3d11_1.h>
#include <wrl/client.h>

#include <array>
#include <cstdint>
#include <memory>
#include <vector>

namespace dl
{
/// Which pictures a skinned model is in: the ones of the world, or the photos (Models::SetSkinnedShown).
enum class SkinnedShown
{
    InTheWorld,
    InPhotos,
};

/// Every shader object and input layout of Models: made together by BuildShaders, put in place by UseShaders.
struct ShaderSet
{
    Microsoft::WRL::ComPtr<ID3D11VertexShader> sceneVS;      // models.hlsl VSMain: the objects
    Microsoft::WRL::ComPtr<ID3D11PixelShader> scenePS;       // models.hlsl PSMain: the light of everything
    Microsoft::WRL::ComPtr<ID3D11PixelShader> townHolePS;    // PSTownHole: the depth of what hides the traveller, seen through
    Microsoft::WRL::ComPtr<ID3D11PixelShader> townPS;        // PSTown: the light of the town
    Microsoft::WRL::ComPtr<ID3D11InputLayout> sceneLayout;   // MeshVertex
    Microsoft::WRL::ComPtr<ID3D11VertexShader> batchVS;      // models.hlsl VSBatched: the baked town
    Microsoft::WRL::ComPtr<ID3D11InputLayout> batchLayout;   // BatchVertex
    Microsoft::WRL::ComPtr<ID3D11VertexShader> shapeVS;      // models.hlsl VSTownShape: the town in a pass of depth alone
    Microsoft::WRL::ComPtr<ID3D11InputLayout> shapeLayout;   // ShapeVertex
    Microsoft::WRL::ComPtr<ID3D11VertexShader> plantVS;      // models.hlsl (plants.hlsli) VSPlant: a plant, an instance
    Microsoft::WRL::ComPtr<ID3D11InputLayout> plantLayout;   // PlantVertex and, per instance, PlantInstance
    Microsoft::WRL::ComPtr<ID3D11PixelShader> plantNearPS;   // PSPlantNear: the same beside the eye, where they fade
    Microsoft::WRL::ComPtr<ID3D11PixelShader> plantPS;       // PSPlant: the wood and the core of a crown
    Microsoft::WRL::ComPtr<ID3D11PixelShader> leafPS;        // PSLeaf: the cards, cut by the leaf picture
    Microsoft::WRL::ComPtr<ID3D11VertexShader> grassVS;      // models.hlsl (grass.hlsli) VSGrass: the blades of a tuft, an instance
    Microsoft::WRL::ComPtr<ID3D11InputLayout> grassLayout;   // GrassTuft, per instance
    Microsoft::WRL::ComPtr<ID3D11PixelShader> grassPS;       // PSGrass
    Microsoft::WRL::ComPtr<ID3D11PixelShader> leafShadowPS;  // PSLeafShadow: the cards in the shadow pass
    Microsoft::WRL::ComPtr<ID3D11PixelShader> skyPS;         // models.hlsl PSSky
    Microsoft::WRL::ComPtr<ID3D11PixelShader> skyMapPS;      // models.hlsl PSSkyMap: the sky the sea mirrors
    Microsoft::WRL::ComPtr<ID3D11VertexShader> fullScreenVS; // ripple.hlsl VSMain: one triangle over the screen
    Microsoft::WRL::ComPtr<ID3D11PixelShader> ripplePS;      // ripple.hlsl PSMain
    Microsoft::WRL::ComPtr<ID3D11PixelShader> rippleMaskPS;  // ripple.hlsl MaskPS
    Microsoft::WRL::ComPtr<ID3D11PixelShader> gradePS;       // post.hlsl PSGrade: the picture graded onto the screen
    Microsoft::WRL::ComPtr<ID3D11PixelShader> bloomPrefilterPS; // post.hlsl PSBloomPrefilter: what glows, at half size
    Microsoft::WRL::ComPtr<ID3D11PixelShader> bloomDownPS;      // post.hlsl PSBloomDown
    Microsoft::WRL::ComPtr<ID3D11PixelShader> bloomUpPS;        // post.hlsl PSBloomUp
    Microsoft::WRL::ComPtr<ID3D11PixelShader> focusTakePS;      // post.hlsl PSFocusTake: what is out of focus, at half size
    Microsoft::WRL::ComPtr<ID3D11PixelShader> focusBlurPS;      // post.hlsl PSFocusBlur
    Microsoft::WRL::ComPtr<ID3D11PixelShader> focusLayPS;       // post.hlsl PSFocusLay: over the sharp picture
    Microsoft::WRL::ComPtr<ID3D11PixelShader> nearestDepthPS;   // post.hlsl PSNearestDepth: the depth at one sample
    Microsoft::WRL::ComPtr<ID3D11PixelShader> resolveColourPS;  // post.hlsl PSResolveColour: the colour at one sample
    Microsoft::WRL::ComPtr<ID3D11PixelShader> wetGroundPS;      // models.hlsl PSWetGround: the town mirrored in the wet ground
    Microsoft::WRL::ComPtr<ID3D11VertexShader> dropsVS;      // rain_drops.hlsl VSMain
    Microsoft::WRL::ComPtr<ID3D11PixelShader> dropsPS;       // rain_drops.hlsl PSMain
    Microsoft::WRL::ComPtr<ID3D11VertexShader> splashVS;     // rain_drops.hlsl VSSplash
    Microsoft::WRL::ComPtr<ID3D11PixelShader> splashPS;      // rain_drops.hlsl PSSplash
    Microsoft::WRL::ComPtr<ID3D11VertexShader> texturedVS;   // models.hlsl VSTextured: the models drawn with a material
    Microsoft::WRL::ComPtr<ID3D11InputLayout> texturedLayout; // TexturedVertex
    Microsoft::WRL::ComPtr<ID3D11PixelShader> texturedPS;    // models.hlsl PSTextured
    Microsoft::WRL::ComPtr<ID3D11PixelShader> cutoutShadowPS; // models.hlsl PSCutoutShadow: the cut in the shadow pass
    Microsoft::WRL::ComPtr<ID3D11PixelShader> characterPS;    // models.hlsl PSCharacter: a skinned MToon material
    Microsoft::WRL::ComPtr<ID3D11VertexShader> skinnedVS;    // models.hlsl VSSkinned: the skinned models
    Microsoft::WRL::ComPtr<ID3D11InputLayout> skinnedLayout; // SkinnedVertex
    Microsoft::WRL::ComPtr<ID3D11VertexShader> outlineVS;    // models.hlsl (character_pass.hlsli) VSOutline
    Microsoft::WRL::ComPtr<ID3D11VertexShader> throughHairVS; // models.hlsl (character_pass.hlsli) VSThroughHair
    Microsoft::WRL::ComPtr<ID3D11PixelShader> outlinePS;     // PSOutline: the line round a figure
    Microsoft::WRL::ComPtr<ID3D11PixelShader> seaStepPS;     // seaenergy.hlsl PSStep: a frame of the glowing sea's energy
};

/// A mesh on the GPU: a shape, or a batch of the town with its squares.
struct GpuMesh
{
    Microsoft::WRL::ComPtr<ID3D11Buffer> vertexBuffer;
    Microsoft::WRL::ComPtr<ID3D11Buffer> indexBuffer;
    UINT indexCount = 0;
    Microsoft::WRL::ComPtr<ID3D11Buffer> shapeVertices; ///< the same triangles by place alone (render/StaticBatch.h ShapeOf)
    Microsoft::WRL::ComPtr<ID3D11Buffer> shapeIndices;
    std::vector<BatchCell> cells; ///< the squares of the ground and their ranges (render/StaticBatch.h)
    std::vector<BatchCell> casts; ///< the same without the back sides of its polygons, for the shadow map (BacksLast)
    std::vector<SlimThing> slim;  ///< its posts, beams and rails (render/SlimThings.h)
};

/// One picture drawn into (the frame's, or one of the ripple's two): colour (the float picture before the grade,
/// kPictureFormat) and depth, both with m_samples samples a pixel, and the colour resolved to one sample, which is
/// what later passes read (MakePicture).
struct LayerTarget
{
    Microsoft::WRL::ComPtr<ID3D11Texture2D> color;
    Microsoft::WRL::ComPtr<ID3D11RenderTargetView> renderView;
    Microsoft::WRL::ComPtr<ID3D11Texture2D> depth;
    Microsoft::WRL::ComPtr<ID3D11DepthStencilView> depthView;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> depthShaderView; ///< the depth with its samples (ResolveDepth)
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> samplesView;     ///< `color` with its samples (ResolveColour); none at 1
    Microsoft::WRL::ComPtr<ID3D11Texture2D> resolved;                 ///< `color` itself when m_samples is 1
    Microsoft::WRL::ComPtr<ID3D11RenderTargetView> resolvedView;      ///< `resolved` drawn into by ResolveColour; none at 1
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> shaderView;      ///< of `resolved`: the bloom, the grade, the ripple
};

/// The copies of the picture and its depth, one sample a pixel (Models::CopyForReflection): the water and the halos read them.
struct ReflectCopies
{
    Microsoft::WRL::ComPtr<ID3D11Texture2D> colour;
    Microsoft::WRL::ComPtr<ID3D11RenderTargetView> colourTarget; ///< written by ResolveColour at more than 1 sample
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> colourView;
    Microsoft::WRL::ComPtr<ID3D11Texture2D> depth; ///< R32_FLOAT: written by ResolveDepth, or a copy at 1 sample
    Microsoft::WRL::ComPtr<ID3D11RenderTargetView> depthTarget;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> depthView;
};

/// One level of the bloom: half the picture, then each half the one before.
struct BloomLevel
{
    Microsoft::WRL::ComPtr<ID3D11Texture2D> color;
    Microsoft::WRL::ComPtr<ID3D11RenderTargetView> renderView;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> shaderView;
    UINT width = 0;
    UINT height = 0;
};

/// The shadow map of one light, and what it was drawn for. Models has two: a switch shows two pictures with a light each.
struct ShadowMaps
{
    Microsoft::WRL::ComPtr<ID3D11Texture2D> texture;
    Microsoft::WRL::ComPtr<ID3D11DepthStencilView> target[2]; ///< the wide box, the near one
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> view;
    scene::Scenery scenery;
    ShadowFit fit; ///< the wide box it was drawn with
    ShadowFit fitNear;
    unsigned frame = 0; ///< Models::m_frameNumber when it was drawn; 0: never, or for another camera
};

struct GpuPlants ///< a prototype and its plants
{
    Microsoft::WRL::ComPtr<ID3D11Buffer> vertices; ///< slot 0: PlantVertex
    Microsoft::WRL::ComPtr<ID3D11Buffer> plants;   ///< slot 1: PlantInstance, one row a plant
    Microsoft::WRL::ComPtr<ID3D11Buffer> indices;  ///< the solid triangles, then the cards
    UINT solidIndices = 0;
    UINT leafIndices = 0;
    float radius = 0.0f; ///< UNITS: metres: the farthest a corner lies from the axis
    float height = 0.0f; ///< UNITS: metres
    float pale = 0.0f;   ///< how pale the undersides of its leaves are; -1: a climber
    DirectX::XMFLOAT4 woodA{}; ///< w: the height the crown begins at (metres)
    DirectX::XMFLOAT4 woodB{};
    std::vector<BatchCell> cells; ///< the squares and their ranges of plants
};

struct GpuGrass
{
    Microsoft::WRL::ComPtr<ID3D11Buffer> tufts;   ///< slot 0: GrassTuft, one row a tuft
    Microsoft::WRL::ComPtr<ID3D11Buffer> indices; ///< the near shape of a tuft, then the far one
    UINT nearIndices = 0;
    UINT farIndices = 0;
    std::vector<BatchCell> cells;   ///< the squares and their ranges of tufts
    std::vector<GrassTuft> rows;    ///< kept: how many of a square to draw is read from their order
};

/// A material as drawn: what the file said and its texture.
struct GpuMaterial
{
    Material material;
    ID3D11ShaderResourceView* baseColor = nullptr; // BORROWS from m_textures, which lives as long as Models
    ID3D11ShaderResourceView* bareColor = nullptr; // BORROWED: drawn in its place while `bare` (SkinModel.h BarePath), null: none
    ID3D11ShaderResourceView* bareShade = nullptr; // BORROWED: the same for the toon texture of the shaded side (kToonShade)
    bool bare = false;                             // the model's removable part is left out (HideSkinnedPart)
    // a skinned MToon material (AddSkinnedModel): its MToon values and the textures t8 .. t12 of
    // shaders/character_pass.hlsli (white where it has none). toon false: lit as the town is (PSTextured)
    bool toon = false;
    SkinToon toonValues;
    std::array<ID3D11ShaderResourceView*, kToonSlots> toonTextures{}; // BORROWED as baseColor; by ToonSlot
};

/// What is worked out from a skinned model for its buffers: kept of one that is put away (Models::PutAwaySkinnedModel), as it takes longer
/// than the upload.
struct SkinnedShape
{
    std::vector<HullWay> ways;
    ShadowShape shadow;
};

/// A skinned model as drawn: its buffers, its draws (material numbers of m_materials), where it stands, its pose.
struct GpuSkinned
{
    Microsoft::WRL::ComPtr<ID3D11Buffer> vertexBuffer;
    Microsoft::WRL::ComPtr<ID3D11Buffer> hullBuffer; ///< the ways of the outline (render/OutlineHull.h), a vertex each
    Microsoft::WRL::ComPtr<ID3D11Buffer> indexBuffer;
    std::shared_ptr<const SkinnedShape> shape; ///< null: it was never put away
    int first = -1;             ///< the one that AddSkinnedModel made, its own number or that of the one it is a copy of
    std::vector<int> materials; ///< its numbers in m_materials, in the order of the model's
    std::vector<SkinPart> parts;
    Microsoft::WRL::ComPtr<ID3D11Buffer> shadowIndexBuffer; ///< the coarser triangles of the shadow pass (render/ShadowShape.h)
    std::vector<SkinPart> shadowParts;                      ///< part by part as `parts`
    int hiddenPart = -1; ///< a part that is not drawn (HideSkinnedPart), -1: none
    bool Hides(const SkinPart& part) const
    {
        return &part - parts.data() == hiddenPart;
    }
    std::vector<Affine> skin;                   ///< one skinning matrix a joint; identity at rest
    SkinFace face;                              ///< the sphere of the face (SkinModel::face)
    Microsoft::WRL::ComPtr<ID3D11Buffer> moves; ///< t13: the face's moves, a float4 a vertex
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> movesView;
    std::vector<float> pendingMoves; ///< SetSkinnedMoves's sums, written to `moves` before the next draw
    bool movesChanged = false;
    Microsoft::WRL::ComPtr<ID3D11Buffer> cloth; ///< t15: the cloth's place and normal, two float4 a vertex
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> clothView;
    std::uint32_t clothFirst = 0; ///< the run of vertices the cloth moves; count 0: none
    std::uint32_t clothCount = 0;
    float clothSpan[2] = {0.0f, 0.0f}; ///< metres at rest: the hem and the top of the cloth
    std::vector<float> pendingCloth; ///< SetSkinnedCloth's places, written to `cloth` before the next draw
    bool clothChanged = false;
    int legs[4] = {-1, -1, -1, -1}; ///< the joints of the left thigh and shin and of the right (LegBend.h); -1: none
    float kneeHeight = 0.0f;        ///< metres at rest
    float seen = 1.0f; ///< SetSkinnedSeen
    bool outlined = false; ///< SetSkinnedOutline
    bool unfit = false;    ///< a pose or a cloth that is no number has been said (SayUnfit)
    bool allToon = true;   ///< every part is lit by PSCharacter, which takes a lamp's pool alone
    float wet = 0.0f;      ///< SetSkinnedWet
    float wetBefore = 0.0f;
    DirectX::XMFLOAT3 position{0.0f, 0.0f, 0.0f};
    float yaw = 0.0f;
    bool rides = false; ///< SetSkinnedRide, and the middle of the boat
    float boat[2] = {0.0f, 0.0f};
    unsigned states = scene::kAllStates;
    SkinnedShown shown = SkinnedShown::InTheWorld;
};
} // namespace dl
