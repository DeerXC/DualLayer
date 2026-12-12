#pragma once

// ModelsInternal.h - what the files of Models share and nothing outside them may use: the paths of the shaders, the
//                    constant buffers as C++ structs (each mirrors a cbuffer of a shader field for field), the built-in
//                    values and the look of the layers. Included only by render/Models*.cpp.
// Files:   Models.cpp         Init, Shutdown, the states, the settings, the keys and Draw
//          ModelsShaders.cpp  every shader: made at Init and again by F5
//          ModelsMeshes.cpp   the shapes, the figure, the baked town and its occlusion map on the GPU
//          ModelsScene.cpp    one picture of a moment: its frame constants, the lamps, the sky, the batch, the objects
//                             and the halos, in the order of DrawObjects
//          ModelsShadow.cpp   the shadow map and the pass that draws into it
//          ModelsLines.cpp    the ink lines
//          ModelsWater.cpp    the copies that the water reflects and the water pass
//          ModelsRain.cpp     the rain of B
//          ModelsRipple.cpp   the two off-screen pictures and the circle of the switch
//          ModelsMaterials.cpp the models drawn with a material: textured shapes, base colour, cutout, two sides
#include "render/Models.h"

#include "core/Assert.h"
#include "core/Log.h"
#include "render/Culling.h"
#include "render/GpuDebug.h"
#include "render/ShaderCompiler.h"
#include "render/ShadowMath.h"

#include <DirectXMath.h>

#include <array>

namespace dl
{

constexpr char kModelsShaderPath[] = "shaders/models.hlsl";
constexpr char kRippleShaderPath[] = "shaders/ripple.hlsl";
constexpr char kPostShaderPath[] = "shaders/post.hlsl";
/// The pictures of the scene before the grade (render/ModelsPost.cpp and the two of the ripple): half floats, so a light
/// may be several times 1 and the darks keep their steps; alpha carries the moment whose grade a pixel takes.
constexpr DXGI_FORMAT kPictureFormat = DXGI_FORMAT_R16G16B16A16_FLOAT;
constexpr char kLinesShaderPath[] = "shaders/lines.hlsl";
constexpr char kRainShaderPath[] = "shaders/rain.hlsl";
constexpr char kRainDropsShaderPath[] = "shaders/rain_drops.hlsl";
inline constexpr int kDetailLevels[] = {8, 16, 32, 64};
constexpr float kShadowHalfDepth =
    160.0f; // UNITS: metres: the shadow box reaches this far toward the light and away from it
constexpr float kShadowAhead =
    0.35f; // the box is centred this part of its radius ahead of the camera, on the ground plane

// KEEP IN SYNC: cbuffer Frame and cbuffer Object in shaders/models.hlsl (field for field).
struct Models::FrameConstants
{
    DirectX::XMFLOAT4X4 viewProjection; // row-major, row vectors: v' = v * M
    DirectX::XMFLOAT3 eye;              // UNITS: metres, world space
    float time;                // UNITS: seconds since the start (the waves of the water)
    DirectX::XMFLOAT3 toLight;          // unit vector from a surface TO the light
    float ambient;
    DirectX::XMFLOAT3 lightColor; // linear
    float lanternMode; // 0: none; 1: this is B, what is inside the circle of the lantern is not drawn; 2: this is the A
                       // inside the circle, what is outside it is not drawn (scene/Lantern.h)
    DirectX::XMFLOAT3 skyUp;    // linear: the sky light on a surface that looks up
    float stars;       // 0 .. 2: the stars of the sky (shaders/sky.hlsli): 0 in A
    DirectX::XMFLOAT3 skyDown; // linear: the ground light on a surface that looks down
    float skyClouds;  // 0 .. 1: the painted clouds of the sky
    DirectX::XMFLOAT3 fogColor;        // linear: the colour of the fog (= the background)
    float fogDensity;         // UNITS: 1 / metres
    DirectX::XMFLOAT3 tint;            // the stone of the city in this layer (multiplies the albedo of the city)
    float weathering;         // 0 .. 1
    DirectX::XMFLOAT4 lantern;         // xyz: the centre of the circle of the lantern (world); w: its radius (metres)
    DirectX::XMFLOAT4 skyRight;        // xyz: camera right / projection x scale; w: additional near-ground fog density
    DirectX::XMFLOAT4 skyUpRay;        // xyz: camera up / projection y scale; w: the height up to which the low mist is whole
    DirectX::XMFLOAT4 skyForward;      // xyz: camera forward; w: solar / lunar halo weight
    DirectX::XMFLOAT4 skyZenith;       // rgb: linear colour; w: gradient enabled
    DirectX::XMFLOAT4X4 lightViewProj; // the world into the shadow map of the sun or the moon (render/ShadowMath.h)
    DirectX::XMFLOAT4 shadow;    // x: one texel of the map (uv), y: depth bias, z: normal offset (metres), w: strength (0: none)
    DirectX::XMFLOAT4 grade;     // x: exposure, y: knee of the shoulder, z: debug view, w: sun scatter
    DirectX::XMFLOAT4 grade2;    // x: the sun in bands, y: the rim, z: saturation, w: vignette (the style of the light)
    DirectX::XMFLOAT4 skyBand;   // x: the sine of the height at which the sky turns from its horizon to its zenith, y: the light on the high clouds, z: the depth the low mist thins over, w: the light it scatters
    DirectX::XMFLOAT4 styleLight; // x: the shadow of the clouds, y: the rings of a lamp, z: the light shafts, w: their samples
    DirectX::XMFLOAT4 styleFar;   // rgb: what the haze is multiplied by far away, a: how far
    DirectX::XMFLOAT4 styleMisc;  // x: the painted blotches, y: the damp near the water, z: the contrast, w: the edge (pixels)
    DirectX::XMFLOAT4 styleMore;  // x: far fog, y: a bright light to grey, z: wet stone, w: overcast sky
    DirectX::XMFLOAT4 sea;        // x: the waves of the sea (0 a mirror, 1 the long swell of A), yzw: unused
    DirectX::XMFLOAT4 styleToon;  // x, y: the cosines of the two steps of the sun, z: the part between them, w: the rim of the city
    DirectX::XMFLOAT4 styleArt;   // x: how much of the occlusion map darkens the sun, y: the rim of a character, z: its width, w: unused
    DirectX::XMFLOAT4 lanternEdge; // rgb: the colour of the edge of the circle of the lantern (linear), a: unused
    DirectX::XMFLOAT4 styleCharacter; // x: the colour a character's texture keeps, y: the sky in its shade, z: the least edge, w: unused
    DirectX::XMFLOAT4 contact;        // xyz: the traveller's feet, w: the radius of the contact shadow (0: none)
    DirectX::XMFLOAT4 contactShape;   // x: strength, y: soft edge, z: stretch away from the sun, w: the height it fades over
    DirectX::XMFLOAT4 gradeMoment;    // x: the moment whose grade the last pass gives this colour (0 A, 1 B; shaders/post.hlsl)
    DirectX::XMFLOAT4 water;          // x: glints of the sun or moon, y: streaks of the lamps, z: the moon's height for the water (0: the sky's), w: the glitter's spread
};

// KEEP IN SYNC: cbuffer Ground in shaders/models.hlsl (field for field). Written once when the town is loaded (SetGround).
struct GroundConstants
{
    DirectX::XMFLOAT4 colour[2][kGroundColours]; // [moment][kind] rgb: linear colour; w: unused
    DirectX::XMFLOAT4 place;                     // x0, z0 of the map, 1 / texel, texel (metres)
    DirectX::XMFLOAT4 size;                      // nx, nz (texels), the blend across an edge, the size of the brush's noise (metres)
    DirectX::XMFLOAT4 slow;                      // the height where the grass greys from, to, the size of a patch of scrub (metres), its share
};
static_assert(sizeof(GroundConstants) == 368, "cbuffer Ground of shaders/models.hlsl is 368 bytes");

struct ObjectConstants
{
    DirectX::XMFLOAT4X4 world;
    DirectX::XMFLOAT4X4 normalMatrix; // inverse transpose of the 3x3 of `world`
    DirectX::XMFLOAT4 color;  // rgb: linear albedo; a: 1 = part of the city (takes the tint and the weathering of the layer)
    DirectX::XMFLOAT4 params; // x: checkered floor, y: shine strength, z: shininess, w: glow (its own light)
};

// KEEP IN SYNC: cbuffer Material in shaders/models.hlsl (field for field).
struct MaterialConstants
{
    DirectX::XMFLOAT4 baseColorFactor; // linear rgb and alpha, times the texture
    DirectX::XMFLOAT4 alpha;           // x: the cutoff (0: opaque, nothing is cut); yzw: unused
    DirectX::XMFLOAT4 faceSphere;      // xyz: the centre of the face's sphere in the world; w: 1 = light with its normals
};

// KEEP IN SYNC: cbuffer Ripple in shaders/ripple.hlsl (field for field).
struct RippleConstants
{
    DirectX::XMFLOAT2 center; // 0 .. 1 over the screen
    float radius;    // UNITS: screen heights
    float ringWidth; // UNITS: screen heights
    float aspect;    // width / height
    float distortion;
    float pad0[2];
    DirectX::XMFLOAT3 glowColor; // linear
    float pad1;
};

// KEEP IN SYNC: cbuffer Lamps in shaders/models.hlsl and kMaxLamps in render/Lights.h.
struct LampConstants
{
    float count[4];           // x: how many lamps are on, y: the part of its range a lamp's pool reaches
    float pos[kMaxLamps][4];  // xyz: where (world), w: range (metres)
    float tint[kMaxLamps][4]; // rgb: colour times strength (linear)
};

// (the size of cbuffer Frame is checked in Models::Init: a private struct cannot be named out here)
static_assert(sizeof(LampConstants) == 1040, "cbuffer Lamps is 65 registers of 16 bytes");
static_assert(sizeof(ObjectConstants) == 160, "cbuffer Object is 10 registers of 16 bytes");
static_assert(sizeof(RippleConstants) == 48, "cbuffer Ripple is 3 registers of 16 bytes");
static_assert(sizeof(MaterialConstants) == 48, "cbuffer Material is 3 registers of 16 bytes");

// ---- the look of the layers (M2). The built-in values; [layer_a] / [layer_b] in config/default.ini change them.
// A is a warm world (a low red sun), B is a cool world (a blue moon from the other side). All colours are linear.
constexpr float kSkyDownScale = 0.28f; // the ground light is this part of the sky light (the same ratio as in M1)

// ---- the ripple (M2). The built-in values; [ripple] in config/default.ini changes them.
constexpr float kDefaultRippleSeconds = 0.9f;      // UNITS: seconds for the circle to cover the screen
constexpr float kDefaultRippleWidth = 0.07f;       // UNITS: screen heights
constexpr float kDefaultRippleDistortion = 0.012f; // UNITS: uv (a part of the screen)
constexpr float kRippleGlow = 0.5f;                // the ring adds this much of the light colour of the layer it opens
constexpr float kRippleOvershoot =
    1.5f; // the circle grows this many ring widths past the corner, so the ring leaves the screen

/// The built-in looks of the two moments, used until the town gives its own (ApplyTownThemes in app/Gpu.cpp). A, the
/// whole city: a low evening sun, warm sandstone, a light haze, a bright sky behind it. B, the city after the storm: a
/// cold light from above, wet dark stone with moss on what looks up, a thick fog that hides what is far. They differ in
/// every channel at once, so that a single glance tells them apart.
inline std::array<Models::Theme, 2> DefaultThemes()
{
    Models::Theme a;
    a.toLight = DirectX::XMFLOAT3(-0.60f, 0.45f, -0.65f); // a low sun, left of and behind the camera at the start: long shadows
    a.lightColor = DirectX::XMFLOAT3(1.45f, 1.05f, 0.70f);
    a.sky = DirectX::XMFLOAT3(0.24f, 0.16f, 0.12f);
    a.clear = DirectX::XMFLOAT3(0.42f, 0.22f, 0.10f); // an evening sky
    a.fogDensity = 0.006f;
    a.tint = DirectX::XMFLOAT3(1.25f, 1.00f, 0.74f); // sandstone
    a.weathering = 0.15f;
    Models::Theme b;
    b.toLight = DirectX::XMFLOAT3(0.20f, 0.95f, -0.25f); // a grey light from high above: short shadows
    b.lightColor = DirectX::XMFLOAT3(0.55f, 0.68f, 0.85f);
    b.sky = DirectX::XMFLOAT3(0.10f, 0.14f, 0.20f);
    b.clear = DirectX::XMFLOAT3(0.045f, 0.065f, 0.09f); // a storm
    b.fogDensity = 0.022f;
    b.tint = DirectX::XMFLOAT3(0.62f, 0.70f, 0.78f); // wet dark stone
    b.weathering = 0.85f;
    return {{a, b}};
}

/// What the passes of one picture share (Models::DrawObjects): made by BeginPicture, read by every pass; only the shadow
/// pass changes it (shadowOn).
struct Models::Picture
{
    DirectX::XMMATRIX view;
    DirectX::XMMATRIX projection;
    DirectX::XMFLOAT3 eye{};     // UNITS: metres, world space
    int layer = 0;               // the moment drawn: 0 A, 1 B
    unsigned layerBit = 1;       // its bit in SceneObject::layerMask
    DirectX::XMFLOAT3 right{};   // camera right / projection x scale (the rays of the sky)
    DirectX::XMFLOAT3 up{};      // camera up / projection y scale
    DirectX::XMFLOAT3 forward{}; // camera forward
    bool wantShadow = false;     // the moment has a light above the horizon and the map exists
    ShadowFit fit;               // the shadow box (valid when wantShadow)
    bool shadowOn = false;       // the map of this moment is drawn: the model shader looks it up
    bool circle = false;         // B with the lantern set down: a circle of A inside it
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
    Microsoft::WRL::ComPtr<ID3D11PixelShader> skyPS;         // models.hlsl PSSky
    Microsoft::WRL::ComPtr<ID3D11VertexShader> fullScreenVS; // ripple.hlsl VSMain: one triangle over the screen
    Microsoft::WRL::ComPtr<ID3D11PixelShader> ripplePS;      // ripple.hlsl PSMain
    Microsoft::WRL::ComPtr<ID3D11PixelShader> gradePS;       // post.hlsl PSGrade: the picture graded onto the screen
    Microsoft::WRL::ComPtr<ID3D11PixelShader> bloomPrefilterPS; // post.hlsl PSBloomPrefilter: what glows, at half size
    Microsoft::WRL::ComPtr<ID3D11PixelShader> bloomDownPS;      // post.hlsl PSBloomDown
    Microsoft::WRL::ComPtr<ID3D11PixelShader> bloomUpPS;        // post.hlsl PSBloomUp
    Microsoft::WRL::ComPtr<ID3D11PixelShader> linesPS;       // lines.hlsl PSMain
    Microsoft::WRL::ComPtr<ID3D11PixelShader> ringsPS;       // rain.hlsl PSMain
    Microsoft::WRL::ComPtr<ID3D11VertexShader> dropsVS;      // rain_drops.hlsl VSMain
    Microsoft::WRL::ComPtr<ID3D11PixelShader> dropsPS;       // rain_drops.hlsl PSMain
    Microsoft::WRL::ComPtr<ID3D11VertexShader> texturedVS;   // models.hlsl VSTextured: the models drawn with a material
    Microsoft::WRL::ComPtr<ID3D11InputLayout> texturedLayout; // TexturedVertex
    Microsoft::WRL::ComPtr<ID3D11PixelShader> texturedPS;    // models.hlsl PSTextured
    Microsoft::WRL::ComPtr<ID3D11PixelShader> cutoutShadowPS; // models.hlsl PSCutoutShadow: the cut in the shadow pass
    Microsoft::WRL::ComPtr<ID3D11PixelShader> characterPS;    // models.hlsl PSCharacter: Shading::Character and Face
    Microsoft::WRL::ComPtr<ID3D11VertexShader> skinnedVS;    // models.hlsl VSSkinned: the skinned models
    Microsoft::WRL::ComPtr<ID3D11InputLayout> skinnedLayout; // SkinnedVertex
};

} // namespace dl
