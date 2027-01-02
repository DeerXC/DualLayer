// Gpu.cpp - every GPU object made, lost and made again (app/Gpu.h): the device, the town, the test figure, the traveller and her motion, the people.
#include "app/Gpu.h"

#include "core/Log.h"
#include "render/CharacterProps.h"
#include "render/Image.h"
#include "render/Material.h"
#include "render/QualitySettings.h"
#include "render/ShaderCompiler.h"
#include "render/SmaaSettings.h"
#include "render/SkinModel.h"
#include "render/StaticBatch.h"
#include "scene/Day.h"
#include "scene/Lamps.h"

#include <algorithm>
#include <cmath>
#include <filesystem>
#include <string>

namespace dl
{

namespace
{

constexpr char kMaterialTestFile[] = "data/test/materials.ini";

/// --material-test: a checker cube and a cut-out leaf about three metres in front of the start, in every prop state, drawn
/// with the materials of data/test/materials.ini (textures from tools/test_textures.py). Nothing of the town changes:
/// without the flag no model is drawn with a material.
void AddMaterialTest(Models& models, const town::TownData& town)
{
    Config file;
    const Config::ParseResult read = file.LoadFile(kMaterialTestFile);
    for (const std::string& error : read.errors)
    {
        DL_LOG_ERROR("Gpu", "%s: %s", kMaterialTestFile, error.c_str());
    }
    Material checker;
    Material leaf;
    std::string error;
    if (!ReadMaterial(file, "checker", checker, error) || !ReadMaterial(file, "leaf", leaf, error))
    {
        DL_LOG_ERROR("Gpu", "%s: %s; no material test", kMaterialTestFile, error.c_str());
        return;
    }
    const float forward[2] = {std::sin(town.spawnYaw), std::cos(town.spawnYaw)}; // x, z (docs/CONVENTIONS.md)
    const float right[2] = {forward[1], -forward[0]};
    MaterialModel cube;
    cube.shape = TexturedShape::Cube;
    cube.material = models.AddMaterial(checker);
    // left of the line of sight (the body of the traveller stands on it and would hide the cube)
    cube.position[0] = town.spawn.x + 3.0f * forward[0] - 1.0f * right[0];
    cube.position[1] = town.spawn.y + 0.5f; // standing on the ground of the start
    cube.position[2] = town.spawn.z + 3.0f * forward[1] - 1.0f * right[1];
    cube.yaw = town.spawnYaw;
    MaterialModel quad;
    quad.shape = TexturedShape::Quad;
    quad.material = models.AddMaterial(leaf);
    quad.position[0] = cube.position[0] + 2.2f * right[0];
    quad.position[1] = town.spawn.y + 0.9f;
    quad.position[2] = cube.position[2] + 2.2f * right[1];
    quad.scale[0] = quad.scale[1] = 1.2f;
    quad.yaw = town.spawnYaw + 0.6f; // turned a little: walking round it shows its back, lit as its front
    models.SetMaterialModels({cube, quad});
    DL_LOG_INFO("Gpu", "material test: a checker cube at %.1f %.1f %.1f and a leaf beside it", cube.position[0],
                cube.position[1], cube.position[2]);
}

constexpr char kSkinTestFile[] = "data/test/figure.dls"; // committed: the traveller when the cooked one is missing
constexpr char kPlayerSkinFile[] = "build/skin/player.dls"; // [player] skin when the config has none
// the traveller's base pose (without clips): the upper arms 70 degrees down from the T-pose, so the
// hands hang beside the thighs clear of the clothes, and the elbows a little bent, as a body at ease holds them
constexpr float kArmDownRadians = 70.0f * 3.14159265f / 180.0f;
constexpr float kElbowBendRadians = 12.0f * 3.14159265f / 180.0f;

constexpr float kRadiansPerDegree = 0.017453293f;
// WHY a second one: these digits are another float in the last places, and the same bits keep the hair's motion as it was tuned
constexpr float kHairRadiansPerDegree = 0.01745329f;

} // namespace

bool Gpu::Init(const Window& window, const Config& config, int adapter)
{
    if (!InitDevice(window, config, adapter) || !BakeTown(config))
    {
        return false;
    }
    if (materialTest)
    {
        AddMaterialTest(models, town);
    }
    LoadTestFigure();
    LoadTraveller(config);
    LoadCast();
    return true;
}

bool Gpu::InitDevice(const Window& window, const Config& config, int adapter)
{
    if (!device->Init(window.Handle(), window.Width(), window.Height(), adapter,
                      config.GetBool("render", "vsync", true)) ||
        !models.Init(device->GetDevice(), config.GetInt("models", "segments", 32)) ||
        !overlay.Init(device->GetDevice()))
    {
        return false;
    }
    timer.Init(device->GetDevice()); // a device without timestamp queries is not an error: the title bar says gpu n/a
    models.SetTimer(&timer);
    const QualitySettings quality = ReadQuality(config); // [render] quality (DESIGN 11)
    models.SetPictureScale(quality.scale);
    models.SetSamples(quality.samples); // the pictures' samples a pixel (DESIGN 12.1)
    models.SetGrassQuality(quality.grass);
    models.SetWetMirror(quality.wetMirror);
    models.SetDepthOfField(quality.depthOfField);
    if (ReadSmaaOn(config))
    {
        smaa.Init(device->GetDevice(), &timer); // a failure is logged: the picture is drawn without it
    }
    photos.Create(device->GetDevice(), static_cast<int>(day::Photos().size())); // a failure is logged
    finder.Init(device->GetDevice()); // a failure is logged: the camera is then raised without its frame
    LogShaderCache(); // every shader of the game is made by now
    models.LoadRipple(config);   // the ripple between the moments: [ripple] in the config
    models.LoadLighting(config); // the shadows, the lamps, the exposure and the four sets of light of the config
    models.ForceLighting(light);
    return true;
}

bool Gpu::BakeTown(const Config& config)
{
    const std::vector<PointLight> lamps = town::TownLamps(town);
    models.SetStaticLamps(lamps); // the street lamps of the town: the renderer chooses the nearest ones every frame
    models.SetSunWindows(town.sunWindows, town.sunThings);
    // the lit cloth of the stage, mirrored by the water as one broad light (docs/DESIGN.md 8.9)
    const auto place = [this](const char* name)
    {
        const auto at = std::find_if(town.places.begin(), town.places.end(), [name](const town::Place& p) { return p.name == name; });
        return at != town.places.end() ? DirectX::XMFLOAT3{at->at.x, at->at.y, at->at.z} : DirectX::XMFLOAT3{};
    };
    models.SetSailPlace(place("the lit sail"), place("the lit sail's side"), place("the lit sail's top"));
    // a batch of the town with the moment each of its lights goes out in it (docs/DESIGN.md 5.1, beat 4)
    const auto bake = [this, &lamps](int state)
    {
        BatchMesh mesh = town.Bake(state);
        town::TimeLights(mesh, lamps);
        return mesh;
    };
    // the town (scene/Town.h): its polygons baked into the base batch that every picture draws and a batch of the props
    // of each prop state (docs/DESIGN.md 12.1)
    models.SetSeaLevel(town.sea); // the drops of the rain end in it, and it has rings of its own
    // sorted into squares of the ground, so that a view draws only the squares it can see ([render] batch_cell). Baked
    // here again after a lost device: Models keeps no copy.
    const float cell = config.GetFloat("render", "batch_cell", 16.0f);
    bool baked = models.SetStaticTown(bake(town::TownData::kBase), cell);
    for (int state = 0; baked && state < scene::kStateCount; ++state)
    {
        baked = models.SetStateProps(state, bake(state), cell);
    }
    if (!baked)
    {
        DL_LOG_ERROR("Gpu", "the static batch of the town could not be made");
        return false;
    }
    // the occlusion map of its hand-made meshes (docs/ARCHITECTURE.md, Hand-made art): without it they are drawn, unshaded by it, and the log
    // says why
    ArtMap artMap;
    std::string error;
    if (town.NeedsArtMap() && !ReadArtMap(town::kArtMap, artMap, error))
    {
        DL_LOG_ERROR("Gpu", "%s: the hand-made town is drawn without its occlusion", error.c_str());
    }
    models.SetArtMap(artMap);
    ArtMap rockNormal, rockPaint;
    if (!ReadArtMap(town::kRockNormal, rockNormal, error) || !ReadArtMap(town::kRockPaint, rockPaint, error))
    {
        DL_LOG_ERROR("Gpu", "%s: the sculpted rock is drawn plain", error.c_str());
    }
    models.SetRockMaps(rockNormal, rockPaint);
    // the plants and the picture of their leaves (docs/DESIGN.md 6.13): without it the island is drawn bare, and the log says why
    Image leaves;
    if (!town.plants.empty() && !ReadImage(town::kLeafPicture, leaves, error))
    {
        DL_LOG_ERROR("Gpu", "%s: the island is drawn without its plants", error.c_str());
    }
    else if (!models.SetPlants(town.BakePlants(), leaves, cell))
    {
        DL_LOG_ERROR("Gpu", "the plants could not be made: the island is drawn without them");
    }
    if (!models.SetGrass(town.grass)) // (docs/DESIGN.md 6.13)
    {
        DL_LOG_ERROR("Gpu", "the grass could not be made: the ground is drawn bare");
    }
    models.SetGround(town.ground); // the colours of the ground (docs/DESIGN.md 7.13)
    models.SetShore(town.shore);   // the distance of the sea from the coast, for its glow (docs/DESIGN.md 6.6)
    return true;
}

void Gpu::LoadTestFigure()
{
    // --skin-test: the figure on the planks of the pier, 2.2 m ahead of the start and 1.1 m right, facing it, in every
    // prop state, so that its shadow falls on the deck (4 m ahead and 2.4 m left it stood in the water off the pier's end);
    // read again after a lost device, as the materials are
    skinFigureIndex = -1;
    if (!skinTest)
    {
        return;
    }
    std::string skinError;
    const std::string file = skinFile.empty() ? std::string(kSkinTestFile) : skinFile;
    if (!ReadSkinModel(file, skinFigure, skinError))
    {
        DL_LOG_ERROR("Gpu", "%s; no skin test", skinError.c_str());
        return;
    }
    if (!skinProp.empty())
    {
        // --skin-prop: a box 12 cm a side, of wood, hanging 10 cm under the joint as the figure stands at rest
        const float size[3] = {0.12f, 0.12f, 0.12f};
        const float wood[3] = {0.30f, 0.16f, 0.07f};
        Affine under;
        under.m[3][1] = -0.10f;
        if (!AttachProp(skinFigure, skinProp.c_str(), PropBox(size, wood), under, skinError))
        {
            DL_LOG_WARN("Gpu", "--skin-prop: %s", skinError.c_str());
        }
    }
    models.PreparePictures({&skinFigure});
    skinFigureIndex = models.AddSkinnedModel(skinFigure, "Models.Skinned.TestFigure");
    const float forward[2] = {std::sin(town.spawnYaw), std::cos(town.spawnYaw)}; // x, z
    const float right[2] = {forward[1], -forward[0]};
    skinFigurePlace[0] = town.spawn.x + 2.2f * forward[0] + 1.1f * right[0];
    skinFigurePlace[1] = town.spawn.y;
    skinFigurePlace[2] = town.spawn.z + 2.2f * forward[1] + 1.1f * right[1];
    skinFigurePlace[3] = town.spawnYaw + 3.14159265f; // the figure faces its +Z: turned round, it faces the start
    // its face: a seed of its own, so it does not blink with the traveller; --skin-face shows one by name
    skinFigureFace = CharacterFace(skinFigure, 2u);
    if (!skinFace.empty() && !skinFigureFace.SetFace(skinFace))
    {
        DL_LOG_WARN("Gpu", "--skin-face %s: the figure has no expression of that name", skinFace.c_str());
    }
    skinFigureClock = 0.0f;
    skinFigureSprings.Reset();
    skinFigureGaze = CharacterGaze(skinFigure);
    AnimateSkinTest(0.0f);
    DL_LOG_INFO("Gpu", "skin test: %zu joints, %zu vertices at %.1f %.1f %.1f", skinFigure.joints.size(),
                skinFigure.vertices.size(), skinFigurePlace[0], skinFigurePlace[1], skinFigurePlace[2]);
}

void Gpu::LoadTraveller(const Config& config)
{
    // the traveller: the cooked character of --player-skin, else [player] skin, in its base pose until its clips move
    // it; read again after a lost device. The model and its clips are never committed, so a fresh clone has
    // neither: then the committed test figure stands in, and the log says how to cook the real one
    playerSkinIndex = -1;
    const std::string wanted =
        !playerSkinFile.empty() ? playerSkinFile : config.GetString("player", "skin", kPlayerSkinFile);
    travellerWanted = wanted;
    std::string skinError;
    std::string travellerFile = wanted;
    if (!ReadSkinModel(travellerFile, playerSkin, skinError))
    {
        // WHY an error when the file is there: it was cooked for another version of the game, and a check that walks through the story with the test
        // figure in her place would pass
        log::Write(std::filesystem::exists(wanted) ? log::Level::Error : log::Level::Warn, "Gpu",
                   "%s; the test figure stands in. To cook the traveller: python tools/skin/cook.py "
                   "player_leg.vrm %s, with --tights build/skin/tights.png when the figure wears tights "
                   "(the mask made first by tools/skin/tights.py), then its clips (docs/BUILD.md)",
                   skinError.c_str(), wanted.c_str());
        travellerFile = kSkinTestFile;
        if (!ReadSkinModel(travellerFile, playerSkin, skinError))
        {
            DL_LOG_ERROR("Gpu", "%s; no traveller is drawn", skinError.c_str());
            return;
        }
    }
    // the skirt over the legs in place of its springs, when the figure has VRoid's skirt springs and a cage
    std::string skirtError;
    playerSkirtMesh = SkirtMesh{};
    playerSkirt.Reset();
    if (BuildSkirt(playerSkin, "Skirt", playerSkirtMesh, skirtError))
    {
        RemoveSprings(playerSkin, "Skirt");
        playerHands.Set(playerSkin);
        DL_LOG_INFO("Gpu", "traveller's skirt: %u columns of %u links over %zu vertices of the body",
                    playerSkirtMesh.columns, playerSkirtMesh.rows - 1 - playerSkirtMesh.band, playerSkirtMesh.body.size());
    }
    else
    {
        DL_LOG_INFO("Gpu", "traveller's skirt stays on springs: %s", skirtError.c_str());
    }
    playerSleeves.Reset();
    if (!BuildSleeves(playerSkin, playerSleeveMesh, skirtError))
    {
        playerSleeveMesh = SleeveMesh{};
    }
    RemoveSprings(playerSkin, "SleeveLeft"); // they only tell where the sleeves are
    RemoveSprings(playerSkin, "SleeveRight");
    RemoveSprings(playerSkin, "Bust"); // the body has no swing of its own; what follows it is hair and cloth
    models.PreparePictures({&playerSkin});
    playerSkinIndex = models.AddSkinnedModel(playerSkin, "Models.Skinned.Traveller");
    models.SetSkinnedOutline(playerSkinIndex, playerOutlined);
    playerCameraPart = FindPart(playerSkin, FindJoint(playerSkin, "camera"));
    models.SetSkinnedClothSpan(playerSkinIndex, playerSkirtMesh.rest);
    playerFace = CharacterFace(playerSkin, 1u);
    playerSprings.Reset();
    const auto radians = [&config](const char* key, float degrees) { return std::clamp(config.GetFloat("motion", key, degrees), 1.0f, 180.0f) * kHairRadiansPerDegree; };
    const float root = radians("hair_swing", 16.0f);
    const float tip = radians("hair_swing_tip", 22.0f);
    const float hung = radians("camera_swing", 15.0f);
    const float collar = radians("collar_swing", 14.0f);
    const float scarf = radians("scarf_swing", 17.0f);
    const float hem = radians("hem_swing", 25.0f);
    const float bob = radians("bob_swing", 22.0f);
    const float carried = config.GetFloat("motion", "swing_carried", 0.0f);
    const float hairAir = config.GetFloat("motion", "hair_air", 0.0f);
    const float hemAir = config.GetFloat("motion", "hem_air", 0.0f);
    for (SkinSpring& spring : playerSkin.springs)
    {
        const bool cloth = spring.name == "Hem" || spring.name == "Collar" || spring.name == "Scarf";
        spring.carried = carried;
        spring.air = spring.name == "Hair" || spring.name == "Bob" ? hairAir : cloth ? hemAir : 0.0f; // the camera is too heavy for it
        for (std::size_t n = 0; n < spring.joints.size(); ++n)
        {
            float& most = spring.joints[n].swingMost;
            most = spring.name == "Hair"     ? (n == 0 ? root : tip)
                   : spring.name == "Camera" ? hung
                   : spring.name == "Collar" ? collar
                   : spring.name == "Scarf"  ? scarf
                   : spring.name == "Hem"    ? hem
                   : spring.name == "Bob"    ? bob
                                             : most;
        }
    }
    playerSkinPose = SkinMatrices(playerSkin, RelaxedPose(playerSkin, kArmDownRadians, kElbowBendRadians));
    DL_LOG_INFO("Gpu", "traveller: %s, %zu joints, %zu vertices", travellerFile.c_str(), playerSkin.joints.size(),
                playerSkin.vertices.size());
    LoadTravellerMotion(config, travellerFile);
}

void Gpu::LoadTravellerMotion(const Config& config, const std::string& travellerFile)
{
    // its clips: the file of the same name beside it with .dla (tools/skin/keyed.py); without them it stands
    // in the base pose, and the log says why
    const std::size_t dot = travellerFile.find_last_of('.');
    const std::string clipFile = travellerFile.substr(0, dot) + ".dla";
    std::vector<SkinClip> clips;
    std::string clipError;
    playerGait = ClipGait{};
    if (!ReadSkinClips(clipFile, playerSkin, clips, clipError) || !playerGait.Set(playerSkin, clips, clipError))
    {
        DL_LOG_INFO("Gpu", "traveller clips: %s; it stands in the base pose", clipError.c_str());
        return;
    }
    const std::vector<float>& own = playerGait.GaitSpeeds();
    DL_LOG_INFO("Gpu", "traveller clips: %s, walk %.2f m/s, run %.2f m/s, sprint %s", clipFile.c_str(), own[0],
                own[1], own.size() > 2 ? std::to_string(own[2]).substr(0, 4).c_str() : "none");
    // the graph of what is shown when, and the foot IK: [motion] in the config
    MotionSettings motion;
    motion.landingDip = config.GetFloat("motion", "landing_dip", motion.landingDip);
    playerStates = ClipStates{};
    playerStates.SetSettings(motion);
    MotionGraph graph;
    const std::string graphFile = config.GetString("motion", "graph", "data/motion/player.graph");
    if (!graph.Read(graphFile, clipError) || !playerStates.Set(std::move(graph), playerGait, clipError))
    {
        DL_LOG_ERROR("Gpu", "traveller: no motion graph (%s), base pose", clipError.c_str());
        playerGait = ClipGait{};
    }
    FootIkSettings ik;
    ik.reachUp = config.GetFloat("motion", "ik_reach_up", ik.reachUp);
    ik.reachDown = config.GetFloat("motion", "ik_reach_down", ik.reachDown);
    ik.hipsDropMax = config.GetFloat("motion", "ik_hips_drop_max", ik.hipsDropMax);
    ik.swingSpeed = config.GetFloat("motion", "ik_swing_speed", ik.swingSpeed);
    ik.lockRelease = config.GetFloat("motion", "ik_lock_release", ik.lockRelease);
    ik.lockReturnSeconds = config.GetFloat("motion", "ik_lock_return_seconds", ik.lockReturnSeconds);
    ik.lockSpeed = config.GetFloat("motion", "ik_lock_speed", ik.lockSpeed);
    ik.stepSeconds = config.GetFloat("motion", "ik_step_seconds", ik.stepSeconds);
    ik.stepTurn = config.GetFloat("motion", "ik_step_turn", 45.0f) * kRadiansPerDegree;
    if (!playerFeet.Set(playerSkin, ik))
    {
        DL_LOG_INFO("Gpu", "traveller: no humanoid legs, no foot IK");
    }
    playerLook.Set(playerSkin, LookSettings{});
    playerIdle.Set(IdleSettings{});
    playerGaze = CharacterGaze(playerSkin);
    playerHold.Set(playerSkin, playerGait.Find("hold_keg"), playerGait.Find("hold_rope_l"), playerGait.Find("hold_rope_r"),
                   playerGait.Find("hold_lamp"));
    playerArms.Set(playerSkin, {config.GetFloat("motion", "arm_late", 0.030f), config.GetFloat("motion", "hand_late", 0.050f)});
    {
        ArmSwaySettings sway;
        sway.gain = config.GetFloat("motion", "arm_sway", sway.gain);
        sway.swings = config.GetFloat("motion", "arm_swings", sway.swings);
        playerSway.Set(playerSkin, sway);
    }
    playerSteps.Set(playerSkin);
    if (!playerLean.Set(playerSkin, ReadLeanSettings(config)))
    {
        DL_LOG_INFO("Gpu", "traveller: no spine, no lean");
    }
    if (!playerReach.Set(playerSkin))
    {
        DL_LOG_INFO("Gpu", "traveller: carries no camera to take from her back");
    }
}

void Gpu::LoadCast()
{
    std::string rows;
    std::string error;
    std::vector<cast::Member> members;
    if (!tsv::ReadFile("data/cast.tsv", rows, error) || !cast::Parse(rows, members, error))
    {
        DL_LOG_ERROR("Gpu", "data/cast.tsv: %s; the people are placeholders", error.c_str());
    }
    for (cast::Member& member : members)
    {
        if (member.name == "nagi" && !travellerWanted.empty())
        {
            member.file = travellerWanted; // she is the same figure where she is steered and where she is not
        }
    }
    cast.Init(models, members);
    animals.Init(models);
    washing.Init(models);
    smoke.Init(models);
    left.Init(models);
}

void Gpu::Shutdown()
{
    overlay.Shutdown();
    finder.Shutdown();
    photos.Release();
    smaa.Shutdown();
    models.Shutdown();
    timer.Shutdown();
    device->Shutdown();
}

bool Gpu::Recover(const Window& window, const Config& config, int adapter)
{
    Shutdown();
    device = std::make_unique<Device>(); // a new object: a Device that was lost is never reused
    return Init(window, config, adapter);
}

} // namespace dl
