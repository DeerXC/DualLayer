#pragma once

// ModelsInternal.h - what the files of Models share and nothing outside them may use: the paths of the shaders, the
//                    constant buffers as C++ structs (each mirrors a cbuffer of a shader field for field), the built-in
//                    values and the look of the layers. Included only by render/Models*.cpp.
// Files:   Models.cpp         Init, Shutdown, the states, the pictures and their samples, the settings, the keys and Draw
//          ModelsShaders.cpp  every shader: made at Init and again by F5
//          ModelsMeshes.cpp   the shapes, the figure, the baked town and its occlusion map on the GPU
//          ModelsScene.cpp    one picture of a moment: its frame constants, the lamps, the sky, the batch, the objects
//                             and the halos, in the order of DrawObjects
//          ModelsShadow.cpp   the shadow map and the pass that draws into it
//          ModelsWater.cpp    the copies of the picture at one sample (the water, the halos, the rain) and the water pass
//          ModelsRain.cpp     the rain of B
//          ModelsRipple.cpp   the two off-screen pictures and the circle of the switch
//          ModelsMaterials.cpp the models drawn with a material: textured shapes, base colour, cutout, two sides
//          ModelsPlants.cpp   the plants: prototypes, instances, the leaf picture and the pass that draws them
//          ModelsGrass.cpp    the grass: its tufts on the GPU and the pass that draws them
//          ModelsSeaGlow.cpp  the energy of the glowing sea: its two textures and the step of a frame
//          ModelsSkyMap.cpp   the map of the sky that the sea mirrors: its texture and the pass that draws it
#include "render/Models.h"

#include "core/Assert.h"
#include "core/Log.h"
#include "render/Culling.h"
#include "render/GpuDebug.h"
#include "render/ShaderCompiler.h"
#include "render/ShadowMath.h"
#include "render/SkyMap.h"

#include <DirectXMath.h>

#include <array>

namespace dl
{

constexpr UINT kCoverSize = 2048; ///< texels a side of the map of the cover (ModelsShadow.cpp DrawCoverMap): 7 to 8 cm of the island each
constexpr char kModelsShaderPath[] = "shaders/models.hlsl";
constexpr char kRippleShaderPath[] = "shaders/ripple.hlsl";
constexpr char kPostShaderPath[] = "shaders/post.hlsl";
/// The pictures of the scene before the grade (render/ModelsPost.cpp and the two of the ripple): half floats, so a light
/// may be several times 1 and the darks keep their steps; alpha carries the moment whose grade a pixel takes.
constexpr DXGI_FORMAT kPictureFormat = DXGI_FORMAT_R16G16B16A16_FLOAT;
constexpr char kRainDropsShaderPath[] = "shaders/rain_drops.hlsl";
constexpr char kSeaEnergyShaderPath[] = "shaders/seaenergy.hlsl";
/// The energy of the glowing sea (render/SeaEnergy.h): one half float a texel.
constexpr DXGI_FORMAT kSeaEnergyFormat = DXGI_FORMAT_R16_FLOAT;
constexpr float kRadiansPerDegree = 0.017453293f;
inline constexpr int kDetailLevels[] = {8, 16, 32, 64};
constexpr float kShadowHalfDepth =
    160.0f; // UNITS: metres: the shadow box reaches this far toward the light and away from it
constexpr float kShadowAhead =
    0.35f; // the box is centred this part of its radius ahead of the camera, on the ground plane

constexpr std::size_t kContactOthers = 10; // KEEP IN SYNC: CONTACT_OTHERS in shaders/frame.hlsli

// KEEP IN SYNC: cbuffer Frame and cbuffer Object in shaders/models.hlsl (field for field).
struct Models::FrameConstants
{
    DirectX::XMFLOAT4X4 viewProjection; // row-major, row vectors: v' = v * M
    DirectX::XMFLOAT3 eye;              // UNITS: metres, world space
    float time;                // UNITS: seconds since the start (the waves of the water)
    DirectX::XMFLOAT3 toLight;          // unit vector from a surface TO the light
    float ambient;
    DirectX::XMFLOAT3 lightColor; // linear
    float skyCover;               // 0 .. 1: how many of the heaps of cloud stand in the sky (sky_cloud_cover)
    DirectX::XMFLOAT3 skyUp;    // linear: the sky light on a surface that looks up
    float stars;       // 0 .. 2: the stars of the sky (shaders/sky.hlsli): 0 in A
    DirectX::XMFLOAT3 skyDown; // linear: the ground light on a surface that looks down
    float skyClouds;  // 0 .. 1: the clouds and the banks of the sky, how strong
    DirectX::XMFLOAT3 fogColor;        // linear: the sky at the horizon
    float fogDensity;         // UNITS: 1 / metres, at the sea
    DirectX::XMFLOAT3 tint;            // the stone of the city in this layer (multiplies the albedo of the city)
    float weathering;         // 0 .. 1
    DirectX::XMFLOAT4 skyRight;        // xyz: camera right / projection x scale; w: the metres over which the fog thins by e
    DirectX::XMFLOAT4 skyUpRay;        // xyz: camera up / projection y scale; w: the height up to which the stone is damp
    DirectX::XMFLOAT4 skyForward;      // xyz: camera forward; w: solar / lunar halo weight
    DirectX::XMFLOAT4 skyZenith;       // rgb: linear colour; w: the value of the shaded side of a cloud (sky_cloud_shade)
    DirectX::XMFLOAT4X4 lightViewProj; // the world into the shadow map of the sun or the moon (render/ShadowMath.h)
    DirectX::XMFLOAT4 shadow;    // x: one texel of the map (uv), y: depth bias, z: normal offset (metres), w: strength (0: none)
    DirectX::XMFLOAT4 grade;     // x: exposure, y: knee of the shoulder, z: debug view, w: 1 after the storm (frame.hlsli StormLook)
    DirectX::XMFLOAT4 grade2;    // x: the sun in bands, y: the rim, z: saturation, w: vignette (the style of the light)
    DirectX::XMFLOAT4 skyBand;   // x: the sine of the height at which the sky turns from its horizon to its zenith, y: the light on the clouds, z: the height the damp ends over, w: the metres before the fog begins
    DirectX::XMFLOAT4 styleLight; // x: the shadow of the clouds, y: 1 when the map of the cover is there, z: the light shafts, w: their samples
    DirectX::XMFLOAT4 styleFar;   // rgb: what the haze is multiplied by far away, a: how far
    DirectX::XMFLOAT4 styleMisc;  // x: the painted blotches, y: the damp near the water, z: the contrast, w: the edge (pixels)
    DirectX::XMFLOAT4 styleMore;  // x: the most the fog takes, y: a bright light to grey, z: wet stone, w: overcast sky
    DirectX::XMFLOAT4 sea;        // x: the ripples of the sea (0 a mirror), y: the swell's height, z: its length (metres), w: its bearing (radians)
    DirectX::XMFLOAT4 styleToon;  // x, y: the cosines of the two steps of the sun, z: the part between them, w: the rim of the city
    DirectX::XMFLOAT4 styleArt;   // x: how much of the occlusion map darkens the sun; y, z: its middle and deep tones, w: the cuts' width
    DirectX::XMFLOAT4 contact;        // xyz: the traveller's feet, w: the radius of the contact shadow (0: none)
    DirectX::XMFLOAT4 contactShape;   // x: strength, y: soft edge, z: stretch away from the sun, w: the height it fades over
    DirectX::XMFLOAT4 gradeMoment;    // x: the grade the last pass gives this colour (Picture::grade; shaders/post.hlsl), y: the strength of the wind, z: the size of a pixel at one metre, w: the quality of the grass
    DirectX::XMFLOAT4 water;          // x: the image of the sun or moon on the water, y: the images of the lamps, z: the wind's bearing (radians), w: the sea level
    DirectX::XMFLOAT4 windows;        // rgb: the light of a lit window (its colour times its glow, linear), w: the share of the windows lit
    DirectX::XMFLOAT4 cloudRim;       // rgb: the rim of a cumulus round a low sun (sky_cloud_rim, linear, over the exposure), w: fog_sky
    DirectX::XMFLOAT4 seaGlow;        // rgb: the core of the sea's glow (sea_glow_colour times sea_glow, linear, over the exposure), w: metres of a whole byte of the shore map (0: none)
    DirectX::XMFLOAT4 shoreMap;       // the shore map over the ground: x, z its south-west corner, 1 / its width, 1 / its depth (metres)
    DirectX::XMFLOAT4 seaDeep;        // rgb: the sea's own colour toward the horizon (sea_deep, linear, over the exposure), w: sea_crests
    DirectX::XMFLOAT4 seaEnergy;      // the energy of the glowing sea (render/SeaEnergy.h, over the shore map): x sea_glow_fade, y what it counts for; z: the seconds since the surge began (SetSurge), w unused
    DirectX::XMFLOAT4 skyFlat;        // rgb: linear: the sky light on a surface that looks straight up (SkyLightOf), w: night_dim
    DirectX::XMFLOAT4 seaShallow;     // rgb: the sea's own colour seen steeply (sea_shallow, linear, over the exposure), w: sea_foam
    DirectX::XMFLOAT4 nightBlue;      // rgb: the blue of the night at a luminance of 1 (MakeStyle), w: look_night_blue
    DirectX::XMFLOAT4 contactOthers[kContactOthers]; // the feet of the other people nearest to the eye, as contact; w 0 ends the list
};

// KEEP IN SYNC: cbuffer Step in shaders/seaenergy.hlsl (field for field). Written once a frame (StepSeaGlow).
struct SeaStepConstants
{
    DirectX::XMFLOAT4 step;  // x: a texel's side, y: the part of the energy left, z: the frame's seconds, w: metres of a byte of the map
    DirectX::XMFLOAT4 swell; // x: the swell's bearing (radians), y: the time (seconds), zw unused
    DirectX::XMFLOAT4 shore; // the map of the distance from the coast, which the energy covers: corner (world x, z), 1 / width, 1 / depth
    DirectX::XMFLOAT4 stir;  // x, y: the traveller's feet (world x, z), z: the energy added there this frame, w unused
};
static_assert(sizeof(SeaStepConstants) == 64, "cbuffer Step of shaders/seaenergy.hlsl is 64 bytes");

// KEEP IN SYNC: cbuffer Ground in shaders/ground.hlsli (field for field). Written once when the town is loaded (SetGround).
struct GroundConstants
{
    DirectX::XMFLOAT4 colour[2][kGroundColours]; // [moment][kind] rgb: linear colour; w: unused
    DirectX::XMFLOAT4 place;                     // x0, z0 of the map, 1 / texel, texel (metres)
    DirectX::XMFLOAT4 size;                      // nx, nz (texels), the blend across an edge, the size of the brush's noise (metres)
    DirectX::XMFLOAT4 slow;                      // the height where the grass greys from, to, the size of a patch of scrub (metres), its share
};
static_assert(sizeof(GroundConstants) == 368, "cbuffer Ground of shaders/ground.hlsli is 368 bytes");

struct ObjectConstants
{
    DirectX::XMFLOAT4X4 world;
    DirectX::XMFLOAT4X4 normalMatrix; // inverse transpose of the 3x3 of `world`
    DirectX::XMFLOAT4 color;  // rgb: linear albedo; a: 1 = part of the city (takes the tint and the weathering of the layer)
    DirectX::XMFLOAT4 params; // x: the material code (scene/SceneData.h), y: shine strength, z: shininess, w: glow (its own light)
};

// KEEP IN SYNC: cbuffer Material in shaders/models.hlsl (field for field).
struct MaterialConstants
{
    DirectX::XMFLOAT4 baseColorFactor; // linear rgb and alpha, times the texture
    DirectX::XMFLOAT4 alpha;           // x: the cutoff (0: opaque, nothing is cut); y: 1 = alpha-to-coverage; zw: unused
    DirectX::XMFLOAT4 faceSphere;      // xyz: the centre of the face's sphere in the world; w: 1 = light with its normals
    DirectX::XMFLOAT4 faceAhead;       // xyz: the way the head looks, in the world; w: 1 = the face has its drawn shade (t14)
    DirectX::XMFLOAT4 faceSide;        // xyz: the head's +x, in the world
};

// KEEP IN SYNC: cbuffer Ripple in shaders/ripple.hlsl (field for field).
struct RippleConstants
{
    DirectX::XMFLOAT2 center; // 0 .. 1 over the screen
    float radius;    // UNITS: screen heights
    float ringWidth; // UNITS: screen heights
    float aspect;    // width / height
    float distortion;
    float mask[2];   // ripple.hlsl MaskPS: +1 keeps the outside, -1 the inside; the margin past the edge (screen heights)
    DirectX::XMFLOAT3 glowColor; // linear
    float pad1;
};

// KEEP IN SYNC: cbuffer Lamps in shaders/models.hlsl and kMaxLamps in render/Lights.h.
struct LampConstants
{
    float count[4];           // x: how many lamps are on, y: the part of its range a lamp's pool reaches, z: how far the lights are out (render/IslandLights.h), w: how many times brighter the torch lights the town than its hand (1: no torch)
    float pos[kMaxLamps][4];  // xyz: where (world), w: range (metres)
    float tint[kMaxLamps][4]; // rgb: colour times strength (linear), w: what is left of it while it goes out
    float light[4];           // rgb: the hue of their light on a surface ([lighting] lamp_light, linear), w: unused
};

// (the size of cbuffer Frame is checked in Models::Init: a private struct cannot be named out here)
static_assert(sizeof(LampConstants) == 1056, "cbuffer Lamps is 66 registers of 16 bytes");
static_assert(sizeof(ObjectConstants) == 160, "cbuffer Object is 10 registers of 16 bytes");
static_assert(sizeof(RippleConstants) == 48, "cbuffer Ripple is 3 registers of 16 bytes");
static_assert(sizeof(MaterialConstants) == 80, "cbuffer Material is 5 registers of 16 bytes");

// ---- the ripple (M2). The built-in values; [ripple] in config/default.ini changes them.
constexpr float kDefaultRippleSeconds = 0.9f;      // UNITS: seconds for the circle to cover the screen
constexpr float kDefaultRippleWidth = 0.07f;       // UNITS: screen heights
constexpr float kDefaultRippleDistortion = 0.012f; // UNITS: uv (a part of the screen)
constexpr float kRippleGlow = 0.5f;                // the ring adds this much of the light colour of the layer it opens
constexpr float kRippleOvershoot =
    1.5f; // the circle grows this many ring widths past the corner, so the ring leaves the screen

/// `bytes` of `data` into an immutable buffer.
inline bool MakeBuffer(ID3D11Device* device, const void* data, std::size_t bytes, UINT bind, const char* name, Microsoft::WRL::ComPtr<ID3D11Buffer>& out)
{
    D3D11_BUFFER_DESC desc{};
    desc.Usage = D3D11_USAGE_IMMUTABLE;
    desc.BindFlags = bind;
    desc.ByteWidth = static_cast<UINT>(bytes);
    D3D11_SUBRESOURCE_DATA initial{};
    initial.pSysMem = data;
    const HRESULT hr = device->CreateBuffer(&desc, &initial, &out);
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Models", "%s could not be made (0x%08X)", name, static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(out.Get(), name);
    return true;
}

/// What the passes of one picture share (Models::DrawObjects): made by BeginPicture, read by every pass; only the shadow
/// pass changes it (shadowOn).
struct Models::Picture
{
    DirectX::XMMATRIX view;
    DirectX::XMMATRIX projection;
    DirectX::XMFLOAT3 eye{};     // UNITS: metres, world space
    scene::Scenery scenery;      // what it shows: the prop state (whose batch of props is drawn with the base) and the light
    int grade = 0;               // which of the two grades of the last pass it takes (its alpha: render/Grade.h): 0 on the screen, 1 behind the ripple
    unsigned stateBit = 1;       // its bit in SceneObject::states
    unsigned townBits = 1;       // the same and the night's, for the squares of the town (scene::StateBits)
    DirectX::XMFLOAT3 right{};   // camera right / projection x scale (the rays of the sky)
    DirectX::XMFLOAT3 up{};      // camera up / projection y scale
    DirectX::XMFLOAT3 forward{}; // camera forward
    bool wantShadow = false;     // the moment has a light above the horizon and the map exists
    ShadowFit fit;               // the shadow box (valid when wantShadow)
    bool shadowOn = false;       // the map of this moment is drawn: the model shader looks it up
    float height = 1.0f;         // UNITS: pixels: how high it is (a blade of grass is at least a pixel wide)
    Frustum cameraFrustum;       // what the camera sees, for the squares of the batch
};

/// Every shader object and input layout of Models: made together by BuildShaders, put in place by UseShaders.
struct Models::ShaderSet
{
    Microsoft::WRL::ComPtr<ID3D11VertexShader> sceneVS;      // models.hlsl VSMain: the objects
    Microsoft::WRL::ComPtr<ID3D11PixelShader> scenePS;       // models.hlsl PSMain: the light of everything
    Microsoft::WRL::ComPtr<ID3D11InputLayout> sceneLayout;   // MeshVertex
    Microsoft::WRL::ComPtr<ID3D11VertexShader> batchVS;      // models.hlsl VSBatched: the baked town
    Microsoft::WRL::ComPtr<ID3D11InputLayout> batchLayout;   // BatchVertex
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

} // namespace dl
