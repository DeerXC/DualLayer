// Models.h - the renderer of the town: the island baked into one static batch and drawn in a scenery (a prop state and
//            a set of light: scene/Scenery.h), the things, the traveller, the water, the sky and the passes over the picture (bloom,
//            grade, rain, the ripple).
// Owns:      the shaders, the input layouts, the constant buffers, the render states, the GPU meshes and textures,
//            the four sets of light, and the ripple that goes from one scenery to another. Meshes are made on the CPU
//            (MeshData, the town file; tested without a window); this class only puts them on the GPU.
// Shader:    compiled at run time from shaders/models.hlsl, ripple.hlsl, post.hlsl, rain_drops.hlsl and seaenergy.hlsl
//            (working directory = the project folder).
// Depth:     each picture has its own depth, multisampled like its colour (SetSamples), cleared by Draw. State: Draw
//            puts back every state it changes (render targets, viewport, rasterizer, depth, blend, input assembler,
//            shaders, and the slots b0-b6, t0-t7, s0-s3; render/StateGuard.h says which are left), so the code that
//            draws before or after it does not notice that it ran.
// Scenery:   every object carries a mask of the prop states it is in (scene/SceneData.h). While one scenery is on the
//            screen, only the objects of its state are drawn, into the float picture that the last pass grades onto the
//            screen (render/ModelsPost.cpp). GoTo starts a ripple (LayerRipple.h): while it runs BOTH sceneries, the one on the
//            screen and the one behind the ripple, are drawn into two off-screen pictures, each only on its side of the
//            circle (a mask in the depth: ModelsRipple.cpp), and a circle that opens from the centre of the screen shows
//            the new one inside and the old one outside.
// Targets:   the two off-screen pictures are made with the frame's picture, not at the first switch (it stalled), and
//            again when the window size changes; they live until Shutdown.
// Objects:   a table of scene::SceneObject (scene/SceneData.h), given every frame by SetObjects and drawn one by one.
// Materials: textured shapes drawn with a material (render/Material.h: a base colour texture, cutout, two sides), added
//            by AddMaterial and placed by SetMaterialModels; drawn after the objects, material by material
//            (ModelsMaterials.cpp). The textures are read once each (render/TextureCache.h). Like the town, they are
//            given again after a lost device (app/Gpu.cpp).
// Skinned:   characters cooked by tools/skin/cook.py (render/SkinModel.h), added by AddSkinnedModel and posed by
//            SetSkinnedPose; drawn after the material models with their materials, moved by VSSkinned and the joint
//            palette (cbuffer Joints, b5), in the picture and in the shadow pass (ModelsSkinned.cpp).
// Static:    the fixed town is baked by its owner (scene/Town.h) into one vertex buffer that every state draws
//            (render/StaticBatch.h: each vertex holds the colour before the storm and after it), given once by SetStaticTown.
//            The town's batch is sorted into squares of the ground; a pass draws only the squares its
//            view can see (render/Culling.h): the camera, the shadow box.
//            Nothing of them is kept on the CPU: after a lost device Gpu::Init bakes and gives them again.
// Light:     each picture is drawn in one of four sets of light (render/LightingSet.h, [light.*] in the config: the
//            scenery's, or the one --light forces). Its sun or moon casts shadows into a shadow map (an orthographic box that follows the
//            camera, drawn with the same shaders and no pixel shader but the cut of leaves and cutouts: render/ShadowMath.h), the lamps of the moment
//            (render/Lights.h: the fixed lamps of the town and the moving one, the torch, at most kMaxLamps chosen
//            every frame)
//            light every surface, the sum is bent by a soft shoulder, and the halos (kMatHalo objects) are added over
//            the lit lamps. All of it is set by LightingSettings ([lighting]) and the set; a shadow map that cannot
//            be made switches the shadows off and the rest goes on.
// Rain:      a set with rain (the storm night, docs/DESIGN.md 6.11) has it: after everything else of its picture,
//            DrawRain draws the drops (thousands of quads that live in the world, depth tested:
//            shaders/rain_drops.hlsl), set by RainSettings ([rain] in the config); the stone is wet, the sky
//            overcast and the fog thicker (the registers styleMore.z and .w of cbuffer Frame). The plain view (key
//            L) has none. A pass that cannot be made is not an error: the log says so.
// Timer:     a GpuTimer (render/GpuTimer.h), when one is given, measures the shadow pass, the scene (its sky, water
//            and rain) and the HUD.
// Keys:      app/TownSession.cpp reads the keyboard (app/Input.h; the focus rules live there) and calls
//            ToggleWireframe / CycleDetail.
// Threading: main thread only.
#pragma once

#include "core/Config.h"
#include "render/ArtMap.h"
#include "render/BloomSettings.h"
#include "render/DepthOfField.h"
#include "render/CharacterLook.h"
#include "render/GpuTimer.h"
#include "render/Grass.h"
#include "render/LayerRipple.h"
#include "render/LightingSettings.h"
#include "render/Lights.h"
#include "render/Material.h"
#include "render/MeshData.h"
#include "render/Plants.h"
#include "render/RainSettings.h"
#include "render/ShadowMath.h"
#include "render/SkinModel.h"
#include "render/GroundMap.h"
#include "render/SeaEnergy.h"
#include "render/ShoreMap.h"
#include "render/Image.h"
#include "render/SlimThings.h"
#include "render/StaticBatch.h"
#include "render/TextureCache.h"
#include "scene/SceneData.h"

#include <DirectXMath.h>
#include <d3d11_1.h>
#include <wrl/client.h>

#include <algorithm>
#include <array>
#include <string>
#include <vector>

namespace dl
{
struct Frustum;         // render/Culling.h
struct RippleConstants; // render/ModelsInternal.h

/// Where a figure's head is in the world, for the light of its face (docs/DESIGN.md 6.7).
struct FaceFrame
{
    DirectX::XMFLOAT3 centre{0.0f, 0.0f, 0.0f}; ///< of the face's sphere
    DirectX::XMFLOAT3 ahead{0.0f, 0.0f, 1.0f};  ///< unit: the way it looks
    DirectX::XMFLOAT3 side{1.0f, 0.0f, 0.0f};   ///< unit: the head's +x
};

class Models
{
  public:
    /// The kinds of shape of the objects (scene/SceneData.h).
    using Shape = scene::ShapeKind;

    /// segments: how round the sphere, the cylinder and the torus are (clamped to 6 .. 128). Returns false (and logs
    /// why) if a shader that the scene, the sky, the ripple or the grade needs does not compile, or a resource cannot be
    /// created; nothing is left half-made. Another shader that fails leaves its own pass out.
    /// The scenery that is shown and a running ripple are NOT reset: after a lost device the scene comes back as it was.
    bool Init(ID3D11Device* device, int segments);
    void Shutdown();

    /// Reads [ripple] from the config. A missing key keeps the built-in value, so the program works without it. Call it
    /// after Init and again when F5 reloads the config.
    void LoadRipple(const Config& config);

    /// Reads [lighting] and the four sets [light.*] from the config (render/LightingSettings.h, LightingSet.h) and
    /// applies them: the shadow map is made again when its size changed. Call it after Init and again when F5 reloads
    /// the config.
    void LoadLighting(const Config& config);
    /// The samples of a pixel of the pictures ([render] msaa: 1 off, 4 the default), lowered to what the device can do
    /// for the picture and its depth; the pictures are made again at the next frame. Call it after Init.
    void SetSamples(int requested);
    /// 0.25 .. 1: the picture's width and height as a part of the screen's (render/QualitySettings.h); the grade enlarges it.
    void SetPictureScale(float scale)
    {
        m_pictureScale = std::clamp(scale, 0.25f, 1.0f);
    }

    /// How much of the grass is drawn, 0 .. 1 (render/Grass.h): for a slow GPU. The trees and the flowers do not change: they hold the picture together.
    void SetGrassQuality(float quality) { m_grassQuality = std::clamp(quality, 0.0f, 1.0f); }

    /// Whether the town is mirrored in the wet ground (DrawWetGround): off for a slow GPU. The film of water and the sky in it stay.
    void SetWetMirror(bool on) { m_wetMirror = on; }

    /// Whether close views have a depth of field at all: off for a slow GPU.
    void SetDepthOfField(bool on) { m_focusOn = on; }
    /// What the view of the next frame is about (render/DepthOfField.h); a share of 0: everything is sharp, and no pass runs.
    void SetFocus(const Focus& focus) { m_focus = focus; }

    /// F5: compiles every shader of Models again and uses the new ones (SMAA, the photo print, the finder and the overlay
    /// keep theirs). All or nothing: when one does not compile,
    /// the log has the compiler's message, every old shader stays and the result is false.
    bool ReloadShaders();
    void SetLighting(const LightingSettings& settings);
    /// The timer that measures the parts of the frame. BORROWS: it must outlive the models; nullptr: none.
    void SetTimer(GpuTimer* timer)
    {
        m_timer = timer;
    }
    /// The level of the sea (the town's `sea`): the drops that fall into it are gone.
    void SetSeaLevel(float y)
    {
        m_seaLevel = y;
    }
    /// How high the camera is over the ground below it, in metres: the rain is thinned when it is high (docs/DESIGN.md
    /// 6.11). Call it every frame; 0 is on the ground (no thinning).
    void SetCameraClearance(float metres)
    {
        m_clearance = metres > 0.0f ? metres : 0.0f;
    }
    const LightingSettings& Lighting() const
    {
        return m_lighting;
    }
    /// The set of light a picture of `scenery` is drawn in: the forced one (ForceLighting), else the scenery's own.
    const LightingSet& LightingOf(const scene::Scenery& scenery) const;
    /// --light (main.cpp): every picture is drawn in set `index` (kLightNoon .. kLightClear); -1: each in its own.
    /// Kept over a lost device and F5.
    void ForceLighting(int index)
    {
        m_forcedLighting = index >= 0 && index < kLightingCount ? index : -1;
    }

    /// How far the lights of the island are out (render/IslandLights.h; DESIGN 5.1 beat 4): 0 all on .. 1 all out. The caller
    /// moves it over some seconds; it holds for the clear night, whichever prop state is drawn in it. Kept over a lost device.
    void SetLightsOut(float out)
    {
        m_lightsOut = out > 0.0f ? (out < 1.0f ? out : 1.0f) : 0.0f; // (a NaN is 0)
    }
    /// How bright the lamps behind the sail of the festival's stage and its lanterns are (docs/DESIGN.md 8.9): 0 out .. 1, whatever the
    /// island's lights do. Seen on the festival night while the sail is up (SetSail). Kept over a lost device.
    void SetSailLight(float share)
    {
        m_sailLight = share > 0.0f ? (share < 1.0f ? share : 1.0f) : 0.0f; // (a NaN is 0)
    }
    /// The lit place of that sail, which the water mirrors as one broad light (shaders/water.hlsli SailImage): its middle and the middle of its side and of its top (world).
    void SetSailPlace(const DirectX::XMFLOAT3& middle, const DirectX::XMFLOAT3& side, const DirectX::XMFLOAT3& top)
    {
        m_sailMiddle = middle;
        m_sailAcross = {side.x - middle.x, 0.0f, side.z - middle.z, top.y - middle.y};
    }
    /// That share for a picture of `scenery`: 0 but on the festival night with the sail up.
    float SailLightOf(const scene::Scenery& scenery) const
    {
        return scenery.state == scene::kStateFestival && m_sail == scene::Sail::Up ? m_sailLight : 0.0f;
    }
    /// How the sail of the stage stands (scene::Sail): the squares of the static batch that depend on it follow, as those of SetMended.
    void SetSail(scene::Sail sail)
    {
        m_sail = sail;
    }
    scene::Sail Sail() const
    {
        return m_sail;
    }
    /// How far they are out in a picture of `scenery`: kLightsOn where neither the clear night nor the festival is.
    float LightsOutOf(const scene::Scenery& scenery) const;

    /// How near the storm is on the clear night: 0 the clear night .. 1 the light, the rain and the wind of the storm night. The caller
    /// moves it.
    void SetStormNear(float part);

    /// The storm surge over the quay (docs/DESIGN.md 5.1, beat 5; shaders/surge.hlsli): the seconds since it began, 0 for none. The caller
    /// moves it; no clock runs here.
    void SetSurge(float seconds)
    {
        m_surge = seconds > 0.0f ? seconds : 0.0f; // (a NaN is 0)
    }

    /// The lamps that stay where they are (the street lamps of the town: scene/Lamps.h), copied; survive a lost device.
    void SetStaticLamps(const std::vector<PointLight>& lamps)
    {
        m_fixedLamps = lamps;
    }

    /// The lamps of this frame that move with the body (the torch: scene/Lamps.h TorchLamp), copied. Call it every
    /// frame.
    void SetMovingLamps(const std::vector<PointLight>& lamps)
    {
        m_movingLamps = lamps;
    }

    /// The views of the light (key L): 0 everything, 1 no shadows, 2 no lamps, 3 only the shadow of the sun, 4 only the
    /// lamps, 5 plain (the light without its style: the bands, the clouds, the rim, the shafts and
    /// the grade are left out).
    static constexpr int kDebugViewPlain = 5;
    static constexpr int kDebugViewCount = 6;

    /// What the picture shows instead of the whole light (the views above). Anything else is 0.
    void SetDebugView(int view)
    {
        m_debugView = view >= 0 && view < kDebugViewCount ? view : 0;
    }
    /// Seconds on the clock of the water and the lamps (it always runs): what a flicker outside the renderer must
    /// follow.
    float Time() const
    {
        return m_time;
    }

    void ToggleWireframe();
    /// The next level of detail: 8, 16, 32, 64 segments, then round again to 8.
    void CycleDetail();
    /// Shows `target` in place of the scenery on the screen: a circle opens over it for `seconds` ([ripple] seconds:
    /// RippleSeconds), 0 is a cut. False, and nothing changes, while a ripple runs. Any pair is allowed.
    /// `shape`: Print for the way into a photo.
    bool GoTo(const scene::Scenery& target, float seconds, LayerRipple::Shape shape = LayerRipple::Shape::Round);
    /// The time of a ripple from the config ([ripple] seconds).
    float RippleSeconds() const
    {
        return m_rippleSeconds;
    }
    /// The print through which a photo is entered, as it stands in this frame; false: none.
    bool PrintNow(float finder, float aspect, PrintSquare& print) const
    {
        if (!m_ripple.Active() || m_ripple.Opens() != LayerRipple::Shape::Print)
        {
            return false;
        }
        print = PrintAt(m_ripple.Opened(), finder, aspect);
        return true;
    }

    /// The scenery on the screen; while a ripple runs the one it leaves, outside the circle.
    const scene::Scenery& OnScreen() const
    {
        return m_ripple.OnScreen();
    }
    /// The scenery the screen is going to show, inside the circle (no ripple: the one on the screen). Its prop state is the
    /// one that is solid, so the world that opens up is solid at once.
    const scene::Scenery& Target() const
    {
        return m_ripple.Target();
    }
    /// True while a ripple runs: the follow camera then keeps clear of the surfaces of both states
    /// (TownSession::PlaceEye).
    bool Switching() const
    {
        return m_ripple.Active();
    }
    /// A developer view: a ripple from the evening to the storm night, or back.
    void ToggleStorm();

    /// deltaSeconds: the time of the last frame (limited to 0.1 s: a stall must not make the shapes jump).
    void Update(float deltaSeconds);

    /// The background colour for Device::BeginFrame: the scenery on the screen (during a ripple the circle covers it).
    /// Linear RGBA, alpha = 1.
    void ClearColor(float out[4]) const;

    /// `view` and `projection` are the matrices of the camera (docs/CONVENTIONS.md: row vectors, left-handed); `eye` is
    /// the camera position in the world.
    void Draw(ID3D11DeviceContext* context, const DirectX::XMMATRIX& view, const DirectX::XMMATRIX& projection,
              const DirectX::XMFLOAT3& eye);

    /// The objects that are drawn (BORROWS: the table must stay alive until the next call). The default is none;
    /// a null table or a count of 0 draws none. A new table comes every frame.
    void SetObjects(const scene::SceneObject* objects, int count)
    {
        if (objects != nullptr && count >= 0)
        {
            m_objects = objects;
            m_objectCount = count;
        }
        else
        {
            m_objects = nullptr;
            m_objectCount = 0;
        }
    }

    /// A picture for a photo (docs/DESIGN.md 12.1): `scenery` seen from `eye`, its objects `objects` (read in this call only),
    /// `size` pixels a side, not graded; the traveller, her torch and her shadow are not in it, whoever stands on the screen now.
    /// Call it before Draw. The result is valid until the next call; nullptr (logged) when it could not be made.
    ID3D11ShaderResourceView* DrawPhoto(ID3D11DeviceContext* context, const DirectX::XMMATRIX& view, const DirectX::XMMATRIX& projection,
                                        const DirectX::XMFLOAT3& eye, const scene::Scenery& scenery, const scene::SceneObject* objects,
                                        int count, UINT size);

    /// Fixed geometry that is not made of boxes (the polygons of the town: scene/Town.h), baked by its owner: the base
    /// batch, what is in all four prop states, that every picture draws, sorted into squares of `cellSize` metres (0:
    /// one square, nothing culled) and put on the GPU. Nothing of it is kept on the CPU but its squares: call it after
    /// Init, and again after a new device (Gpu::Init does both). False when it could not be made.
    bool SetStaticTown(BatchMesh mesh, float cellSize);

    /// The props of the prop state `state` (scene::kStateEvening ..; scene/TownBake.h Bake), drawn with the base by
    /// every picture of that state (docs/DESIGN.md 12.1). After Init, as SetStaticTown.
    bool SetStateProps(int state, BatchMesh mesh, float cellSize);

    /// Which of the two nights the pictures of the storm state show (docs/DESIGN.md 8.8): the squares of the static batch that
    /// are in one night only (scene::IsSwitched) follow it. The owner says it every frame (scene/Things.h Mended).
    void SetMended(bool mended)
    {
        m_mended = mended;
    }

    /// The occlusion map of the hand-made town (scene/Town.h kArtMap), as it lies in the file (render/ArtMap.h). An empty one (none, or it could
    /// not be read) leaves a white map: no occlusion. Call it after Init, again after a lost device.
    void SetArtMap(const ArtMap& map);

    /// The map of the kinds of ground (render/GroundMap.h, docs/DESIGN.md 7.13): its kinds and brushes as a texture of
    /// two bytes a texel read as integers (t7), its colours and numbers as a constant buffer (b6); the terrain of the batch reads
    /// them (shaders/ground.hlsli GroundAlbedo). A town without one leaves neither. Call it after Init, again after a
    /// lost device.
    void SetGround(const GroundMap& ground);

    /// The distance of the sea from the coast (render/ShoreMap.h, docs/DESIGN.md 6.6) as a texture of two bytes a texel read
    /// filtered (t18), for the glow of the shore (shaders/seaglow.hlsli). A town without one leaves none, and the sea's shore
    /// does not glow. Call it after Init, again after a lost device.
    void SetShore(const ShoreMap& shore);

    /// The plants of the town (render/Plants.h, docs/DESIGN.md 6.13): each prototype with its plants, sorted into squares of `cellSize`
    /// metres, and the leaf picture (data/plants/leaves.png). False when they could not be made: the island is then drawn bare. Call
    /// it after Init, again after a lost device.
    bool SetPlants(std::vector<PlantShape> shapes, const Image& leaves, float cellSize);

    /// The grass of the town (render/Grass.h, docs/DESIGN.md 6.13). False when its buffers could not be made: the ground is then drawn bare. Call it after Init, again
    /// after a lost device.
    bool SetGrass(const GrassField& grass);

    /// A material for SetMaterialModels: its base colour texture is read now (once per file: render/TextureCache.h;
    /// a missing file is logged and drawn white). Returns its number. Call it after Init, again after a lost device.
    int AddMaterial(const Material& material);

    /// The models drawn with a material (COPIED; a handful: the material test, later the characters). A model whose
    /// material number was not given by AddMaterial is not drawn.
    void SetMaterialModels(const std::vector<MaterialModel>& models)
    {
        m_materialModels = models;
    }

    /// A skinned model (render/SkinModel.h, cooked by tools/skin/cook.py): its materials are added now (AddMaterial)
    /// and its vertices and indices go to the GPU. Drawn at rest at the origin until SetSkinnedPose. Returns its
    /// number, -1 when its buffers could not be made (logged). Call it after Init, again after a lost device.
    int AddSkinnedModel(const SkinModel& model, const char* name);
    /// Before AddSkinnedModel: reads the pictures of all of `figures` side by side and packs them (render/TextureCache.h); without it they are
    /// read one by one and take four times the memory. After the last one an empty list frees what was read.
    void PreparePictures(const std::vector<const SkinModel*>& figures);

    /// The same figure once more, to stand at another place in another pose: it shares the vertices and materials of skinned model
    /// `index` and has a face, a cloth and a pose of its own. Returns its number, -1 when its buffer could not be made (logged).
    int CopySkinnedModel(int index);

    /// Which pictures skinned model `index` is in. WHY the default leaves it out of the photos: Nagi is in none of them.
    enum class Shown
    {
        InTheWorld,
        InPhotos,
    };
    void SetSkinnedShown(int index, Shown shown);

    /// Where skinned model `index` stands (its root at `position`, turned by `yaw` round Y), the prop states it is in, and
    /// its pose: the skinning matrix of every joint (SkinMatrices; COPIED). A list of another length than the model's
    /// joints is ignored.
    void SetSkinnedPose(int index, const DirectX::XMFLOAT3& position, float yaw, unsigned states,
                        const std::vector<Affine>& skin);
    /// Leaves part `part` (SkinModel::parts) of skinned model `index` out of the picture, its outline, its shadow and the shade
    /// painted under it (SkinModel.h BarePath); -1: every part is drawn. A copy of the model shares the painted shade.
    void HideSkinnedPart(int index, int part);
    /// The face of skinned model `index` (render/CharacterFace.h SumMoves: four floats a vertex; COPIED), drawn from
    /// the next frame on. A list of another length than the model's vertices times 4 is ignored. Call it only when
    /// the weights changed: each call uploads the whole list.
    void SetSkinnedMoves(int index, const std::vector<float>& moves);
    /// The share (0 .. 1) of the pixels of skinned model `index` that is drawn, the holes in an even pattern; its shadow stays whole.
    void SetSkinnedSeen(int index, float share);
    /// Whether the outline is drawn round skinned model `index` (DESIGN 6.7: Nagi alone has one); none until it is asked for.
    void SetSkinnedOutline(int index, bool drawn);
    /// How wet skinned model `index` is, 0 .. 1 (render/Wet.h), in the target's moment and, while a ripple runs, in the one before it.
    void SetSkinnedWet(int index, float wet, float before);
    /// 0 .. 1: the rain that falls on a figure there: the moment's, by [rain] and [wet] amount; none in the plain view.
    float RainOnFigures(const scene::Scenery& scenery) const;
    /// [wet] of the config: how fast a figure soaks and dries.
    const WetLook& Wetting() const
    {
        return m_characterLook.wet;
    }
    /// The heights the cloth of skinned model `index` hangs between, from its points `rest` (xyz) at rest: the body there gives way to it in depth
    /// (shaders/character_pass.hlsli VSSkinned).
    void SetSkinnedClothSpan(int index, const std::vector<float>& rest);
    /// The cloth of skinned model `index` (render/Skirt.h Skirt::Drawn: eight floats a vertex of the run of `count`
    /// vertices from `first`; COPIED), drawn from the next frame on in place of the skinning of those vertices. The
    /// first call makes its buffer; a call of another run or length is ignored.
    void SetSkinnedCloth(int index, std::uint32_t first, std::uint32_t count, const std::vector<float>& drawn);
    /// [skirt] of the config, as LoadLighting read it with the rest of a figure's look.
    const SkirtSettings& SkirtLook() const
    {
        return m_characterLook.skirt;
    }

    /// Where the traveller's feet are, for the contact shadow on the ground under them (DESIGN 6.7; [lighting]
    /// character_contact_*). shown false (first person, no figure drawn): no contact shadow.
    void SetContactShadow(const DirectX::XMFLOAT3& feet, bool shown)
    {
        m_contact = DirectX::XMFLOAT4(feet.x, feet.y, feet.z, shown ? 1.0f : 0.0f);
    }

    /// Whether what stands between the camera and the traveller is seen through (shaders/seethrough.hlsli): while the camera follows her,
    /// not in a view that is framed for something else.
    void SetSeenThrough(bool on)
    {
        m_seenThrough = on;
    }

    /// Where the feet of one of the other people are, and the prop states they are there in.
    struct Feet
    {
        DirectX::XMFLOAT3 at;
        unsigned states;
    };
    /// All of them, for their contact shadows; a picture shows those of its state nearest to its eye (kContactOthers).
    void SetPeopleFeet(std::vector<Feet> feet)
    {
        m_peopleFeet = std::move(feet);
    }

    /// Where the traveller's feet are and how fast they move over the ground (metres a second), for the light they stir in
    /// the glowing sea (render/SeaEnergy.h SeaStirEnergy). Call it every frame; out of the water it stirs nothing.
    void SetWaterStir(const DirectX::XMFLOAT3& feet, float speed);

    /// --perf and --shots: the ripple to `target` stands still at `progress` (LayerRipple::Hold).
    void HoldRipple(const scene::Scenery& target, float progress)
    {
        m_ripple.Hold(target, progress);
    }

    /// For the title bar: "2 models | 41 draws | 32 segments | 1,234 triangles | solid | props evening": the prop state
    /// of the scenery the screen is going to show.
    std::wstring StatusLine() const;

  private:
    static constexpr int kShapeCount = static_cast<int>(Shape::Count);

    struct FrameConstants; ///< cbuffer Frame of shaders/frame.hlsli (render/ModelsInternal.h)
    struct Picture;        ///< what the passes of one picture share (render/ModelsInternal.h)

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

    /// Compiles and makes every shader (render/ModelsShaders.cpp). True when all of them worked; what worked is in
    /// `out` either way.
    bool BuildShaders(ShaderSet& out) const;
    /// Puts the shaders of `set` in place of the current ones.
    void UseShaders(ShaderSet& set);

    struct GpuMesh
    {
        Microsoft::WRL::ComPtr<ID3D11Buffer> vertexBuffer;
        Microsoft::WRL::ComPtr<ID3D11Buffer> indexBuffer;
        UINT indexCount = 0;
        Microsoft::WRL::ComPtr<ID3D11Buffer> shapeVertices; ///< the same triangles by place alone (render/StaticBatch.h ShapeOf)
        Microsoft::WRL::ComPtr<ID3D11Buffer> shapeIndices;
        std::vector<BatchCell> cells; ///< the squares of the ground and their ranges (render/StaticBatch.h)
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

    bool CreateMeshes(int segments);
    /// A vertex and an index buffer that never change; the HRESULT of the first call that fails.
    HRESULT CreateFixedBuffers(const void* vertices, std::size_t vertexBytes, const std::vector<std::uint32_t>& indices, const char* name,
                               Microsoft::WRL::ComPtr<ID3D11Buffer>& vertexBuffer, Microsoft::WRL::ComPtr<ID3D11Buffer>& indexBuffer);
    /// A batch of the town sorted into squares and uploaded into `target`; its size logged as `what`.
    bool UploadTown(BatchMesh& mesh, float cellSize, GpuMesh& target, const char* what);
    bool CreateGpuMesh(Shape shape, const MeshData& data);
    bool CreateStates();
    /// A texture of `format` that one pass draws into and a later pass reads: the texture, its render-target view and
    /// its shader view, both of the whole texture. The HRESULT of the first call that fails (the caller logs it).
    HRESULT CreateColorTarget(UINT width, UINT height, DXGI_FORMAT format,
                              Microsoft::WRL::ComPtr<ID3D11Texture2D>& texture,
                              Microsoft::WRL::ComPtr<ID3D11RenderTargetView>& renderView,
                              Microsoft::WRL::ComPtr<ID3D11ShaderResourceView>& shaderView) const;
    /// A picture of this size with m_samples samples a pixel (LayerTarget); the HRESULT of the first call that fails.
    HRESULT MakePicture(UINT width, UINT height, LayerTarget& out) const;
    /// The colour of `target` resolved into `into` (a texture of one sample the size of the picture): each pixel's samples
    /// averaged with the weights of a tone-mapped resolve (shaders/post.hlsl PSResolveColour); nothing at 1 sample. It
    /// leaves `into` bound as the render target.
    void ResolveColour(ID3D11DeviceContext* context, const LayerTarget& target, ID3D11RenderTargetView* into);
    /// One triangle over the bound target, drawn with `pixelShader` (the sky, the ripple, the bloom
    /// and the grade). The caller sets the targets, the viewport, the blend and what the shader reads.
    /// depthState: nullptr draws with no depth test (most passes); the sky and the ripple's mask pass their own.
    void DrawFullScreen(ID3D11DeviceContext* context, ID3D11PixelShader* pixelShader,
                        ID3D11DepthStencilState* depthState = nullptr);
    bool CreateShadowMap(int size);
    void ReleaseShadowMap();
    void DrawObject(ID3D11DeviceContext* context, const scene::SceneObject& object, int& drawCounter);
    bool CreateRippleResources();
    bool EnsureLayerTargets(UINT width, UINT height);
    // ---- the last pass (render/ModelsPost.cpp): the scene is drawn into a float picture, then graded onto the screen
    bool CreatePostResources();
    /// The float picture of the frame, made the first time and again when the size changes (the old one stays if the
    /// new one cannot be made: false).
    bool EnsurePicture(UINT width, UINT height);
    /// The levels of the bloom for a picture of this size (each half the one before); false keeps the bloom off.
    bool EnsureBloomLevels(UINT width, UINT height);
    /// The depth of field of a close view (SetFocus) into the resolved picture; nothing in play, in the plain view or during a switch.
    void DrawFocus(ID3D11DeviceContext* context, const DirectX::XMMATRIX& projection);
    /// The bloom of the picture of the frame into the levels (shaders/post.hlsl): what glows at half size, down the
    /// chain and back up. False (no bloom this frame) when it is off, in the plain view or cannot be made.
    bool DrawBloom(ID3D11DeviceContext* context);
    /// The picture of the frame graded onto `screen` (shaders/post.hlsl): the grade of one of the two pictures of a switch by its alpha, with the
    /// bloom of DrawBloom when `bloom`.
    void DrawGrade(ID3D11DeviceContext* context, ID3D11RenderTargetView* screen, const D3D11_VIEWPORT& viewport,
                   bool bloom);
    /// The picture `target` as it is now, one sample a pixel, into m_reflect.colour and m_reflect.depth: the colour
    /// resolved, the depth the nearest of each pixel's samples (ResolveDepth). The water reflects them, the halos read the
    /// depth. After everything opaque and before the water; it leaves `target` bound.
    /// False (the copies are released: the water keeps its sky, no halos) when they cannot be made.
    bool CopyForReflection(ID3D11DeviceContext* context, const LayerTarget& target);
    /// The nearest sample of each pixel of `target`'s depth into m_reflect.depth (shaders/post.hlsl PSNearestDepth).
    void ResolveDepth(ID3D11DeviceContext* context, const LayerTarget& target);
    /// Unbinds the copies of CopyForReflection from the water's slots.
    void UnbindReflection(ID3D11DeviceContext* context);
    bool CreateRainResources();
    /// The drops of the rain of `light` over the picture that is bound (6.11), after everything else. The
    /// frame buffer must hold the frame of that picture (the shadow map and the lamps are read from it). Nothing is drawn
    /// and nothing is changed for a set without rain (LightingSet::rain), in the plain view or when the rain is off.
    void DrawRain(ID3D11DeviceContext* context, const LightingSet& light, const DirectX::XMMATRIX& projection);
    int TriangleTotal() const;
    int VisibleModelCount() const;

    /// Sets everything the objects of the scene need (not the render target).
    void BindScenePipeline(ID3D11DeviceContext* context);
    /// One picture of `scenery` into `target`, which is bound: the passes below, in this order
    /// (render/ModelsScene.cpp). `grade`: which of the two grades of the last pass it takes (0 OnScreen, 1 Target).
    void DrawObjects(ID3D11DeviceContext* context, const DirectX::XMMATRIX& view, const DirectX::XMMATRIX& projection,
                     const DirectX::XMFLOAT3& eye, const scene::Scenery& scenery, int grade, const LayerTarget& target);
    // ---- the passes of one picture, each in the file of its subject (render/ModelsInternal.h lists them)
    Picture BeginPicture(const DirectX::XMMATRIX& view, const DirectX::XMMATRIX& projection,
                         const DirectX::XMFLOAT3& eye, const scene::Scenery& scenery, int grade) const;
    FrameConstants MakeFrame(const Picture& picture) const;
    // the fields of one subject each (`light`: the set of the picture)
    void SetSkyFields(FrameConstants& frame, const Picture& picture, const LightingSet& light) const;
    void SetShadowFields(FrameConstants& frame, const Picture& picture) const;
    void SetStyleFields(FrameConstants& frame, const Picture& picture, const LightingSet& light) const;
    void SetSeaFields(FrameConstants& frame, const Picture& picture, const LightingSet& light) const;
    bool WriteFrame(ID3D11DeviceContext* context, const FrameConstants& frame);
    // ---- the static town (render/ModelsTown.cpp)
    /// The base of the town and the props of the state that is drawn.
    std::array<const GpuMesh*, 2> TownParts(const Picture& picture) const;
    void DrawTown(ID3D11DeviceContext* context, const Picture& picture);
    /// The depth of the town in `frustum` (null: all of it) into the depth target that is bound; the caller has unbound the pixel shader. Returns
    /// the draw calls.
    int CastTown(ID3D11DeviceContext* context, const Picture& picture, const Frustum* frustum);
    /// The vertices, indices and vertex shader of one part, for a pass that needs more than its places.
    void BindTown(ID3D11DeviceContext* context, const GpuMesh& town);
    /// The squares `order` of one part from its shape; the pipeline of the objects is bound again after it. Returns the draw calls.
    int DrawTownShape(ID3D11DeviceContext* context, const GpuMesh& town, const std::vector<std::uint32_t>& order);
    /// Whether a square reaches between the eye of the picture and the traveller, where what hides them is seen through
    /// (shaders/seethrough.hlsli); false with no figure in the picture.
    bool SeesThrough() const
    {
        return m_seenThrough && m_contact.w > 0.0f && !m_inPhoto;
    }
    /// The things of `slim` that stand before the figure, the most hiding first, into m_slimNear.
    void PickSlim(const Picture& picture, const std::vector<SlimThing>& slim);
    /// m_slimNear into the constant buffer of townHolePS.
    void WriteSlim(ID3D11DeviceContext* context);
    /// Whether a part of one of m_slimNear can lie in the square.
    bool HoldsSlim(const BatchCell& cell) const;
    bool BeforeFigure(const Picture& picture, const BatchCell& cell) const;
    /// Moves the squares of m_cellOrder that `picks` holds for to m_cellNear, in their order.
    template <typename Picks> void TakeNear(const std::vector<BatchCell>& cells, Picks picks)
    {
        const auto rest = std::stable_partition(m_cellOrder.begin(), m_cellOrder.end(), [&](std::uint32_t i) { return picks(cells[i]); });
        m_cellNear.assign(m_cellOrder.begin(), rest);
        m_cellOrder.erase(m_cellOrder.begin(), rest);
    }
    void WriteLamps(ID3D11DeviceContext* context, const Picture& picture);
    void DrawShadowPass(ID3D11DeviceContext* context, Picture& picture);
    bool DrawCasters(ID3D11DeviceContext* context, const Picture& picture, const ShadowFit& fit, ID3D11DepthStencilView* slice);
    /// The map of the cover: the height of the highest thing over each place of the ground, the town seen from straight above
    /// (ModelsShadow.cpp). Made at the first storm night drawn after a town is set, then kept.
    void DrawCoverMap(ID3D11DeviceContext* context, const Picture& picture);
    bool EnsureCoverMap();
    void DrawSkyMap(ID3D11DeviceContext* context, const LayerTarget& target);
    void DrawSky(ID3D11DeviceContext* context);
    void DrawOpaque(ID3D11DeviceContext* context, const Picture& picture);
    void DrawThings(ID3D11DeviceContext* context, const Picture& picture);
    void DrawWater(ID3D11DeviceContext* context);
    /// The town mirrored in the wet ground of the storm night (shaders/wetground.hlsli); nothing where the set has no rain.
    void DrawWetGround(ID3D11DeviceContext* context, const scene::Scenery& scenery);
    void DrawHalos(ID3D11DeviceContext* context, const Picture& picture);
    bool CreateMaterialResources();
    bool WriteObject(ID3D11DeviceContext* context, const DirectX::XMMATRIX& world, const DirectX::XMFLOAT4& color,
                     const DirectX::XMFLOAT4& params);
    void DrawMaterialModels(ID3D11DeviceContext* context, const Picture& picture, bool shadow, int& counter);
    /// The state of material `index` (its raster, its pixel shader, cbuffer Material, its texture); false if the
    /// cbuffer could not be written. Shared by the material models and the skinned ones. `face`: where the
    /// head is and which way it looks, read by a Shading::Face material only.
    bool BindMaterial(ID3D11DeviceContext* context, std::size_t index, bool shadow,
                      const FaceFrame& face = FaceFrame{});
    /// Back to the pipeline of the objects after a pass of materials (the passes after it expect it).
    void RestoreObjectPipeline(ID3D11DeviceContext* context, bool shadow);
    bool CreateLeafPicture(const Image& leaves);
    /// The plants the frustum sees, all prototypes (render/ModelsPlants.cpp); `triangles`: adds those drawn, for the picture only.
    void DrawPlants(ID3D11DeviceContext* context, const Picture& picture, bool shadow, const Frustum& frustum, int& counter,
                    int* triangles = nullptr);
    /// The grass near the eye that the frustum sees (render/ModelsGrass.cpp), after the ground.
    void DrawGrass(ID3D11DeviceContext* context, const Picture& picture);
    bool CreateSkinResources();
    /// The figures that the frustum sees: the camera's for the picture, a slice's for its shadow map.
    void DrawSkinnedModels(ID3D11DeviceContext* context, const Picture& picture, const Frustum& frustum, bool shadow, int& counter);
    /// cbuffer Toon and the toon textures of material `index`, a skinned MToon one (render/CharacterLook.h
    /// MakeToonConstants); `outlinePerMetre` is the outline's width in this picture (OutlinePerMetre). False if the
    /// cbuffer could not be written.
    bool BindToon(ID3D11DeviceContext* context, std::size_t index, const LightingSet& light, float outlinePerMetre);
    /// Both sceneries into the two off-screen pictures, then the circle onto the picture of the frame, whose viewport is
    /// `viewport`. False if the pictures cannot be made or the circle's constants cannot be written: Draw then shows the
    /// target without a ripple.
    bool DrawRipple(ID3D11DeviceContext* context, const DirectX::XMMATRIX& view, const DirectX::XMMATRIX& projection,
                    const DirectX::XMFLOAT3& eye, const D3D11_VIEWPORT& viewport);
    // ---- its parts (render/ModelsRipple.cpp)
    RippleConstants RippleOfFrame(const D3D11_VIEWPORT& viewport) const;
    /// `ripple` into cbuffer Ripple. `keep`: the side the mask keeps, +1 outside the circle, -1 inside; the composite: 0.
    bool WriteRipple(ID3D11DeviceContext* context, RippleConstants ripple, float keep);
    /// One scenery into its picture, only where it is seen. `side`: 0 the one on the screen, outside the circle, 1 the one
    /// behind the ripple, inside it.
    void DrawMaskedPicture(ID3D11DeviceContext* context, const DirectX::XMMATRIX& view, const DirectX::XMMATRIX& projection,
                           const DirectX::XMFLOAT3& eye, int side, const D3D11_VIEWPORT& viewport, const RippleConstants& ripple);
    bool CompositeRipple(ID3D11DeviceContext* context, const D3D11_VIEWPORT& viewport, const RippleConstants& ripple);

    Microsoft::WRL::ComPtr<ID3D11Device> m_device;
    ShaderSet m_shaders;
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_frameBuffer;
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_objectBuffer;
    Microsoft::WRL::ComPtr<ID3D11RasterizerState> m_solidState;
    Microsoft::WRL::ComPtr<ID3D11RasterizerState> m_wireState;
    Microsoft::WRL::ComPtr<ID3D11DepthStencilState> m_depthState;
    Microsoft::WRL::ComPtr<ID3D11BlendState> m_blendState;
    Microsoft::WRL::ComPtr<ID3D11BlendState> m_coverageBlend;     // a cut-out material: alpha-to-coverage
    Microsoft::WRL::ComPtr<ID3D11BlendState> m_waterBlend;        // blended by alpha over what is behind it
    Microsoft::WRL::ComPtr<ID3D11DepthStencilState> m_waterDepth; // water: tested against the depth, not written
    Microsoft::WRL::ComPtr<ID3D11DepthStencilState> m_layerDepth; // a figure's eyes: as water, and at the same depth too
    Microsoft::WRL::ComPtr<ID3D11DepthStencilState> m_equalDepth; // the light of the town: where its own depth stands, not written
    const scene::SceneObject* m_sea = nullptr;                    // the sea of the picture being drawn (DrawThings)
    std::vector<const scene::SceneObject*> m_halos;               // the halos of a frame (reused)
    // ---- light
    LightingSettings m_lighting;
    std::array<LightingSet, kLightingCount> m_sets{}; // the four sets of light, by kLightNoon .. kLightClear
    LightingSet m_stormComing;                        // the clear night with SetStormNear's part of the storm in it
    float m_stormNear = 0.0f;                         // SetStormNear
    float m_surge = 0.0f;                             // UNITS: seconds: SetSurge
    float m_lightsOut = 0.0f;                         // SetLightsOut
    int m_forcedLighting = -1;                        // --light: the set of every picture; -1: the scenery's own
    RainSettings m_rain;
    GpuTimer* m_timer = nullptr;           // BORROWED: see SetTimer
    std::vector<PointLight> m_fixedLamps;  // the lamps of the town
    std::vector<PointLight> m_movingLamps; // the torch (every frame)
    int m_debugView = 0;
    int m_shadowSize = 0;
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_lampBuffer;
    Microsoft::WRL::ComPtr<ID3D11BlendState> m_additiveBlend; ///< the bloom's levels, added
    Microsoft::WRL::ComPtr<ID3D11BlendState> m_haloBlend;     ///< the halos: added; a covering one (kMatHaloOver) dims what is behind it
    Microsoft::WRL::ComPtr<ID3D11Texture2D> m_shadowTexture;
    Microsoft::WRL::ComPtr<ID3D11DepthStencilView> m_shadowDsv[2]; // the wide box, the near one
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_shadowSrv;
    Microsoft::WRL::ComPtr<ID3D11SamplerState> m_shadowSampler;
    Microsoft::WRL::ComPtr<ID3D11RasterizerState> m_shadowRaster;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_coverMap; // t22: what stands over the ground (DrawCoverMap)
    Microsoft::WRL::ComPtr<ID3D11DepthStencilView> m_coverTarget;
    unsigned m_coverBits = 0; // the props the map holds (Picture::townBits); 0: not drawn yet
    std::array<GpuMesh, kShapeCount> m_meshes;
    // ---- the static batches: the base, drawn by every picture, and the props of each prop state (docs/DESIGN.md 12.1)
    GpuMesh m_batch;
    std::array<GpuMesh, scene::kStateCount> m_stateBatches;
    bool m_mended = false; ///< the night of a mended aerial (SetMended)
    scene::Sail m_sail = scene::Sail::Half;           // SetSail
    float m_sailLight = 0.0f;                         // SetSailLight
    DirectX::XMFLOAT3 m_sailMiddle{};                 // SetSailPlace
    DirectX::XMFLOAT4 m_sailAcross{};                 // xyz to the side, w to the top
    // ---- the plants (render/Plants.h, ModelsPlants.cpp)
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
    std::vector<GpuPlants> m_plants;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_leafPicture; // t21, read with s1
    // ---- the grass (render/Grass.h, ModelsGrass.cpp)
    struct GpuGrass
    {
        Microsoft::WRL::ComPtr<ID3D11Buffer> tufts;   ///< slot 0: GrassTuft, one row a tuft
        Microsoft::WRL::ComPtr<ID3D11Buffer> indices; ///< the near shape of a tuft, then the far one
        UINT nearIndices = 0;
        UINT farIndices = 0;
        std::vector<BatchCell> cells;   ///< the squares and their ranges of tufts
        std::vector<GrassTuft> rows;    ///< kept: how many of a square to draw is read from their order
    };
    GpuGrass m_grass;
    int m_drawCalls = 0;
    int m_batchTriangles = 0; ///< the triangles of the static batch drawn in the picture this frame (culled)
    std::vector<std::uint32_t> m_cellNear;  ///< those drawn with the shader of what is near (TakeNear)
    std::vector<std::uint32_t> m_cellOrder; ///< the squares of the batch a pass draws, in its order (kept: no allocation)
    std::vector<Feet> m_peopleFeet;
    bool m_seenThrough = false;
    DirectX::XMFLOAT4 m_contact = DirectX::XMFLOAT4(0.0f, 0.0f, 0.0f, 0.0f); // the traveller's feet; w 0: no contact shadow
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_artMap; // t5 of the batch: the occlusion map (white when none)
    Microsoft::WRL::ComPtr<ID3D11SamplerState> m_artSampler;   // s2: trilinear and anisotropic, clamped
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_groundMap; // t7 of the batch: the kinds of ground and brushes (none: no map)
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_groundBuffer;          // b6 of the batch: their colours and numbers
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_shoreMap;  // t18 of the water: the distance from the coast (none: no map)
    float m_shoreByte = 0.0f;                                     // metres of a whole byte of it (0: no map; cbuffer Frame seaGlow.w)
    DirectX::XMFLOAT4 m_shorePlace = DirectX::XMFLOAT4(0.0f, 0.0f, 0.0f, 0.0f); // its corner and 1 / its size (Frame shoreMap)
    TextureCache m_textures;                                     // the colour textures of materials, each file once
    Microsoft::WRL::ComPtr<ID3D11SamplerState> m_colourSampler; // s3: the colour textures, wrapped, anisotropic
    // ---- the map of the sky that the sea mirrors (render/SkyMap.h, ModelsSkyMap.cpp)
    Microsoft::WRL::ComPtr<ID3D11RenderTargetView> m_skyMapTarget;
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_skyMapView; // t20: every level
    Microsoft::WRL::ComPtr<ID3D11SamplerState> m_skyMapSampler;    // s5: wrapped across, clamped down, trilinear
    bool CreateSkyMap();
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
    std::vector<GpuMaterial> m_materials;
    std::vector<MaterialModel> m_materialModels;
    std::array<GpuMesh, static_cast<std::size_t>(TexturedShape::Count)> m_texturedMeshes;
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_materialBuffer;             // b4: cbuffer Material
    /// A skinned model as drawn: its buffers, its draws (material numbers of m_materials), where it stands, its pose.
    struct GpuSkinned
    {
        Microsoft::WRL::ComPtr<ID3D11Buffer> vertexBuffer;
        Microsoft::WRL::ComPtr<ID3D11Buffer> hullBuffer; ///< the ways of the outline (render/OutlineHull.h), a vertex each
        Microsoft::WRL::ComPtr<ID3D11Buffer> indexBuffer;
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
        float wet = 0.0f;      ///< SetSkinnedWet
        float wetBefore = 0.0f;
        DirectX::XMFLOAT3 position{0.0f, 0.0f, 0.0f};
        float yaw = 0.0f;
        unsigned states = scene::kAllStates;
        Shown shown = Shown::InTheWorld;
    };
    /// A face buffer of `vertices` moves, all 0, for `model`; false when it could not be made (logged).
    bool MakeMoves(GpuSkinned& model, std::size_t vertices, const char* name);
    // ---- the parts of DrawSkinnedModels, one model each (ModelsSkinned.cpp)
    void UploadPendingMoves(ID3D11DeviceContext* context, GpuSkinned& model);
    bool WritePalette(ID3D11DeviceContext* context, const GpuSkinned& model, float wet, bool shadow);
    static FaceFrame FaceFrameOf(const GpuSkinned& model, const DirectX::XMMATRIX& world);
    void DrawOpaqueParts(ID3D11DeviceContext* context, const GpuSkinned& model, const FaceFrame& face, bool shadow,
                         const LightingSet& light, float outlinePerMetre, int& counter);
    void DrawOutline(ID3D11DeviceContext* context, const GpuSkinned& model, const FaceFrame& face, const LightingSet& light,
                     float outlinePerMetre, int& counter);
    /// The eyes and the brows of a figure, after its opaque parts.
    void DrawBlendedParts(ID3D11DeviceContext* context, const GpuSkinned& model, const FaceFrame& face,
                          const LightingSet& light, float outlinePerMetre, int& counter);
    std::vector<GpuSkinned> m_skinnedModels;
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_jointBuffer;               // b5: cbuffer Joints, the joint palette
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_toonBuffer;                // b7: cbuffer Toon, one material's MToon values
    CharacterLook m_characterLook; // [character] of the config: the outline and the rim of a figure
    int m_segments = 32;
    /// The drawn table as a range, so that a loop reads "for (const SceneObject& object : Objects())".
    struct ObjectRange
    {
        const scene::SceneObject* first;
        const scene::SceneObject* last;
        const scene::SceneObject* begin() const
        {
            return first;
        }
        const scene::SceneObject* end() const
        {
            return last;
        }
    };
    ObjectRange Objects() const
    {
        return {m_objects, m_objects + m_objectCount};
    }
    const scene::SceneObject* m_objects = nullptr; // BORROWED: see SetObjects
    int m_objectCount = 0;
    bool m_wireframe = false;
    float m_time = 0.0f; // seconds since the start (always runs): the waves of the water

    float m_grassQuality = 1.0f; ///< SetGrassQuality
    bool m_wetMirror = true;     ///< SetWetMirror
    bool m_focusOn = true;       ///< SetDepthOfField

    // ---- the samples of a pixel (SetSamples)
    UINT m_samples = 1;
    // ---- the copies of the picture and its depth, one sample a pixel (CopyForReflection): the water, the halos
    struct ReflectCopies
    {
        Microsoft::WRL::ComPtr<ID3D11Texture2D> colour;
        Microsoft::WRL::ComPtr<ID3D11RenderTargetView> colourTarget; ///< written by ResolveColour at more than 1 sample
        Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> colourView;
        Microsoft::WRL::ComPtr<ID3D11Texture2D> depth; ///< R32_FLOAT: written by ResolveDepth, or a copy at 1 sample
        Microsoft::WRL::ComPtr<ID3D11RenderTargetView> depthTarget;
        Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> depthView;
    };
    ReflectCopies m_reflect;
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_resolveBuffer;            // post.hlsl cbuffer Resolve (b8): the exposure
    bool m_reflectWarned = false; // the log says once that the copies cannot be made
    // ---- the rain
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_rainDropBuffer;
    float m_seaLevel = -1.0e6f;                           // UNITS: metres (y): far below everything until SetSeaLevel
    Microsoft::WRL::ComPtr<ID3D11BlendState> m_rainBlend; // result = source.rgb + picture * (1 - source.a)
    float m_clearance = 0.0f; // UNITS: metres: the camera over the ground (SetCameraClearance)
    // ---- the energy of the glowing sea (render/SeaEnergy.h, ModelsSeaGlow.cpp)
    /// The two energy textures over the map of the shore `shore` (each a render view and a shader view; SeaEnergyGridOf), the
    /// constant buffer of the step; made by SetShore, none without a map; false (logged: the sea has no glow) when they cannot be
    /// made. The step's shader is made with the others (BuildShaders).
    bool CreateSeaGlowResources(const ShoreMap& shore);
    /// One step of the energy for the frame, in the light of the pictures that glows (seaenergy.hlsl): once a frame, before the pictures;
    /// nothing for a set without glow, in the plain view or without a map of the shore. It leaves its own target and viewport bound.
    void StepSeaGlow(ID3D11DeviceContext* context);
    Microsoft::WRL::ComPtr<ID3D11RenderTargetView> m_seaEnergyTarget[2];
    Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> m_seaEnergyView[2];
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_slimBuffer;        // models.hlsl cbuffer Slim (b9)
    std::vector<std::pair<float, const SlimThing*>> m_slimNear; // the share left out of each and the thing (WriteSlim)
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_seaStepBuffer;     // seaenergy.hlsl cbuffer Step (b0)
    int m_seaEnergyNow = 0;       // which of the two textures holds the energy of this frame
    SeaEnergyGrid m_seaGrid;      // their texels over the map of the shore
    bool m_seaEnergyLive = false; // false: the textures hold no last frame (the glow was off): cleared before the next step
    float m_seaStepSeconds = 0.0f; // UNITS: seconds: the time of the frame (Update) that the energy has not yet stepped (0 after)
    DirectX::XMFLOAT3 m_stirFeet = DirectX::XMFLOAT3(0.0f, 1.0e6f, 0.0f); // the traveller's feet (SetWaterStir): far over the sea
    float m_stirSpeed = 0.0f;   // UNITS: metres a second over the ground
    bool m_stirWasIn = false;   // the feet were in the water at the last step (a plunge is one burst)
    // ---- the ripple
    LayerRipple m_ripple;
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_rippleBuffer;
    Microsoft::WRL::ComPtr<ID3D11SamplerState> m_sampler;
    Microsoft::WRL::ComPtr<ID3D11RasterizerState> m_noCullState;
    Microsoft::WRL::ComPtr<ID3D11RasterizerState> m_backFaceState; // back faces only: the halos, a figure's outline
    Microsoft::WRL::ComPtr<ID3D11DepthStencilState> m_noDepthState;
    std::array<LayerTarget, 2> m_targets; // [0] = the scenery on the screen, [1] = the one behind the ripple
    // ---- the picture of the frame before the grade and the pass that grades it (render/ModelsPost.cpp)
    LayerTarget m_picture;
    // ---- the picture of a photo and its own copies for the water (DrawPhoto): of the photo's size, so the frame's stay as they are
    LayerTarget m_photoPicture;
    UINT m_photoSize = 0;
    ReflectCopies m_photoReflect;
    bool m_inPhoto = false; // a photo is being drawn: without the traveller and what she carries
    float m_pictureScale = 1.0f; // SetPictureScale
    UINT m_pictureWidth = 0;
    UINT m_pictureHeight = 0;
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_gradeBuffer;
    // ---- the bloom: its levels (half the picture, then each half the one before), its passes and its numbers
    struct BloomLevel
    {
        Microsoft::WRL::ComPtr<ID3D11Texture2D> color;
        Microsoft::WRL::ComPtr<ID3D11RenderTargetView> renderView;
        Microsoft::WRL::ComPtr<ID3D11ShaderResourceView> shaderView;
        UINT width = 0;
        UINT height = 0;
    };
    std::array<BloomLevel, kBloomLevels> m_bloomLevels;
    UINT m_bloomForWidth = 0; // the size of the picture the levels were made for
    UINT m_bloomForHeight = 0;
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_bloomBuffer;
    BloomSettings m_bloom;
    // ---- the depth of field: two pictures of half the size (what is out of focus, and blurred), its numbers, what the view is about
    std::array<BloomLevel, 2> m_focusHalves;
    Microsoft::WRL::ComPtr<ID3D11Buffer> m_focusBuffer;
    DepthOfFieldSettings m_focusSettings;
    Focus m_focus;
    UINT m_targetWidth = 0;
    UINT m_targetHeight = 0;
    float m_rippleSeconds = 0.9f;      // UNITS: seconds for the circle to cover the screen ([ripple] seconds)
    float m_rippleWidth = 0.07f;       // UNITS: screen heights, the width of the bright ring
    float m_rippleDistortion = 0.012f; // UNITS: screen (uv), how far the ring bends the picture
    DirectX::XMFLOAT2 m_rippleCenter = DirectX::XMFLOAT2(0.5f, 0.5f); // 0 .. 1 over the screen
    bool m_rippleDrawn = false; // a composite has reached the screen in this run (logged once)
};
} // namespace dl
