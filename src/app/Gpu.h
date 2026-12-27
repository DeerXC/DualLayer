// Gpu.h - everything that lives on the GPU, made and lost together: the device, the models and the overlay.
// Owns:      the device (a new one is made after a loss: a Device that was lost is never reused), Models, Overlay.
// Borrows:   the town, whose polygons are baked into the static batch at Init.
// Recovery:  a lost device takes all of it, so all of it is made again together (Recover); what lives outside (the
//            town, the body, the camera) is kept.
#pragma once

#include "core/Config.h"
#include "core/Window.h"
#include "app/AnimalFigures.h"
#include "app/LeftFigures.h"
#include "app/ShadeFigures.h"
#include "app/SmokeFigures.h"
#include "app/WashingFigures.h"
#include "app/Cast.h"
#include "render/Device.h"
#include "render/GpuTimer.h"
#include "render/Models.h"
#include "render/Overlay.h"
#include "render/PhotoTargets.h"
#include "render/Smaa.h"
#include "render/ViewfinderPass.h"
#include "render/ClipStates.h"
#include "render/Deeds.h"
#include "render/Footfalls.h"
#include "render/FootIk.h"
#include "scene/Player.h"
#include "render/Attention.h"
#include "render/StepPlan.h"
#include "render/ArmFollow.h"
#include "render/ArmSway.h"
#include "render/Lean.h"
#include "render/SkinClip.h"
#include "render/CharacterFace.h"
#include "render/CharacterGaze.h"
#include "render/SkinModel.h"
#include "render/CameraReach.h"
#include "render/HandRoom.h"
#include "render/HoldPose.h"
#include "render/Skirt.h"
#include "render/Sleeve.h"
#include "render/SpringBones.h"
#include "scene/Camera.h" // Vec3
#include "scene/Town.h"

#include <cstdio>
#include <memory>

namespace dl
{

struct Gpu
{
    explicit Gpu(const town::TownData& townData) : town(townData)
    {
    }

    std::unique_ptr<Device> device = std::make_unique<Device>();
    Models models;
    Overlay overlay;
    Smaa smaa;                  ///< SMAA 1x before the overlay ([render] smaa, read at start); not Ready when off
    ViewfinderPass finder;      ///< the camera at the eye, between the picture and the overlay; without it the game goes on
    PhotoTargets photos;        ///< the photos as drawn last (app/TownSessionPhotos.cpp); not Ready: the photos are plain cards
    GpuTimer timer;             ///< how long the GPU takes for the parts of a frame (the title bar shows it)
    const town::TownData& town; // BORROWS: the town outlives the GPU objects
    bool materialTest = false;  ///< --material-test (main.cpp): Init places the test models of the materials
    int light = -1;             ///< --light (main.cpp): the set of light of every picture (kLightNoon ..); -1: by its scenery
    bool skinTest = false;      ///< --skin-test (main.cpp): Init places the skinned test figure
    std::string skinFile;       ///< --skin-file: a cooked character in its place, at rest; empty: the test figure
    SkinModel skinFigure;       ///< the test figure as read (its joints are posed on the CPU every frame)
    int skinFigureIndex = -1;   ///< its number in Models; -1: none
    float skinFigurePlace[4] = {0, 0, 0, 0}; ///< x, y, z (metres) and yaw (radians) beside the start
    std::string skinFace;          ///< --skin-face: the test figure's face (an expression's name); empty: none
    std::string skinProp;          ///< --skin-prop: the joint that holds a test box (a VRM humanoid name); empty: none
    CharacterFace skinFigureFace;  ///< its expressions and its blink
    SpringBones skinFigureSprings; ///< its hair and skirt, swinging (a T-pose: they settle under gravity)
    CharacterGaze skinFigureGaze;  ///< its eyes toward the camera (the committed figure has no eye joints: a VRoid one)
    float skinFigureClock = 0.0f;  ///< UNITS: seconds of the game's clock at its last AnimateSkinTest
    std::string playerSkinFile; ///< --player-skin: the traveller's cooked character; empty: [player] skin of the config
    std::string travellerWanted; ///< the one of the two that was asked for (LoadTraveller): the ending's figure of her and her portraits follow it
    bool playerOutlined = true; ///< --no-outline: false, somebody else stands in Nagi's place
    SkinModel playerSkin;       ///< that character as read
    int playerSkinIndex = -1;   ///< its number in Models;
                                ///< -1: neither it nor the test figure could be read (no traveller)
    int playerCameraPart = -1;  ///< the part of playerSkin that is the camera with its strap; -1: the model has none
    std::vector<Affine> playerSkinPose; ///< its skinning matrices:
                                        ///< the base pose (RelaxedPose) from Init, the clips' each frame
    ClipGait playerGait;       ///< its clips (the .dla beside the .dls, tools/skin/keyed.py); not Ready: the base pose
    ClipStates playerStates;   ///< what is shown now by the motion graph, and the changes ([motion])
    FootIk playerFeet;         ///< the feet set on the floor under them after the clips ([motion] ik_*)
    StepPlan playerPlan;       ///< where the feet come down on a stair (render/StepPlan.h)
    HoldPose playerHold;       ///< the arms round what she carries
    ArmFollow playerArms;      ///< the arms a little behind the pose ([motion] arm_late, hand_late)
    Footfalls playerSteps;    ///< the feet that came down in this frame (what a footstep sounds by)
    ArmSway playerSway;        ///< and their weight: what the body is thrown into swings them ([motion] arm_sway)
    Lean playerLean;           ///< the back leaned into turns and changes of speed ([motion] lean_*)
    HeadLook playerLook;       ///< the head turned toward what is in reach or a glance (render/Attention.h)
    IdleLife playerIdle;       ///< the breath, the weight from foot to foot and the glances of a still body
    CharacterGaze playerGaze;  ///< the eyes finish the head's look
    CharacterFace playerFace;  ///< the traveller's expressions and blink
    SpringBones playerSprings; ///< the traveller's hair and tie, swinging after the clips (with clips)
    SkirtMesh playerSkirtMesh; ///< its skirt as built from the model (render/Skirt.h); no vertices: the springs swing it
    Skirt playerSkirt;         ///< that skirt's shape and swing, after the springs (with clips)
    HandRoom playerHands;      ///< keeps the hands outside it
    SleeveMesh playerSleeveMesh; ///< wide sleeves (render/Sleeve.h), when a figure that has them is looked at in the traveller's place
    Sleeves playerSleeves;
    std::vector<float> playerCloth; ///< the skirt and the sleeves as one run
    CameraReach playerReach;   ///< the hand that takes the camera from her back
    double playerSkirtMs = 0.0; ///< the CPU's time on it since the last line of the log
    int playerSkirtFrames = 0;
    Cast cast;                    ///< the other people, those of data/cast.tsv whose model is there (app/Cast.h)
    AnimalFigures animals;        ///< the cats and gulls (app/AnimalFigures.h)
    WashingFigures washing;       ///< the washing on the lines (app/WashingFigures.h)
    SmokeFigures smoke;           ///< the smoke of the chimneys (app/SmokeFigures.h)
    ShadeFigures shades;          ///< the shadows at the windows of the saved homes (app/ShadeFigures.h)
    LeftFigures left;             ///< the things left lying (app/LeftFigures.h)
    std::vector<float> faceMoves; ///< the sum of a face's moves, made again when it changes (ShowFace)

    /// --skin-test: the test figure sways (SwayPose) at `seconds` of the game's clock; a --skin-file character stands
    /// at rest (its own joints have no pose yet), its eyes on `lookAt` (the camera; nullptr: ahead). Nothing without
    /// the flags.
    void AnimateSkinTest(float seconds, const Vec3* lookAt = nullptr);
    /// Moves `face` of skinned model `index` on by `dt` seconds and, when it changed, sends its moves to the GPU.
    void ShowFace(int index, const SkinModel& model, CharacterFace& face, float dt);

    /// What the traveller's body did this frame (scene/Player.h), for AnimatePlayerSkin.
    struct PlayerMotion
    {
        float speed = 0.0f;         ///< UNITS: m/s on the ground (held in the air)
        float moved = 0.0f;         ///< UNITS: metres moved on the ground this frame (0 in the air)
        float way[2] = {};          ///< UNITS: metres (x, z) it moved in this frame, by which `moved` is measured
        float dt = 0.0f;            ///< UNITS: seconds
        const char* face = "";      ///< the expression of the line she says (scene/Talk.h ExpressionOf); empty: none
        float faceWeight = 0.0f;    ///< 0 .. 1
        std::vector<float> paces;   ///< the body's walk, jog and sprint (m/s), each shown as its own clip
        bool grounded = true;
        float landWeight = 0.0f;    ///< 0 .. 1
        float bodySpeed = 0.0f;     ///< UNITS: m/s: the body's speed on the ground (Player::WalkSpeedNow), unsmoothed
        float wishSpeed = 0.0f;     ///< UNITS: m/s the keys ask for (Player::WishSpeed; 0: no key)
        float brakeLeft = 0.0f;     ///< UNITS: metres the brake still takes the body (Player::BrakeLeft)
        bool turningBack = false;   ///< the keys point back while the body brakes (Player::TurningBack)
        float reach = 0.0f;         ///< 0 .. 1: how far the camera is from her back to her eye (photo::Viewfinder::Reach)
        Vec3 feet{};                ///< where the model stands (the shown feet)
        float yaw = 0.0f;           ///< its heading (as PlacePlayerSkin)
        float turn = 0.0f;          ///< UNITS: radians from it to the way the keys point, to the right above 0 (0: no key)
        FloorProbe floor;           ///< what a foot stands on under a point: the floor of the town, on a stair its treads (the foot IK)
        FloorProbe ramp;            ///< what the body walks there: on a stair the ramp under the treads
        float stair = 0.0f;         ///< -1 .. 1: how much of a stair is under her, going down below 0
        float going = 0.32f;        ///< UNITS: metres from tread to tread of it
        bool lookSet = false;       ///< something to look at: the thing in reach (E would use it)
        Vec3 lookAt{};              ///< UNITS: metres, world: its handle
        Vec3 camera{};              ///< UNITS: metres, world: the camera (an idle glance goes to it)
        Deed deed = Deed::None;     ///< what she begins in this frame or is at (render/Deeds.h)
        float drive = 0.0f;         ///< loops done of the crank or the ladder she is at
        Holds holds = Holds::None;  ///< what she carries, as long as she does (render/HoldPose.h)
        LineHands line;             ///< and for a line, which hands
        Vec3 wind{};                ///< UNITS: m/s: the air where she stands
    };
    /// With clips: moves the clips on, picks the state of motion (render/ClipStates.h) and its pose,
    /// cross-faded from the last (a start, stop or turn back by its move clip), leans the back into turns and changes of speed (render/Lean.h), sets the feet on the floor (render/FootIk.h) and swings the springs.
    /// Call it before PlacePlayerSkin. Nothing without clips (the base pose stays).
    void AnimatePlayerSkin(const PlayerMotion& motion);
    /// The point of the world the head and the eyes turn to: the thing in reach, else the camera in an idle
    /// glance; false, `out` unchanged, when there is none.
    bool LookPoint(const PlayerMotion& motion, float out[3]) const;
    /// The last layer: the skirt over the legs as posed, and the hands kept outside it (`turns` and the pose follow).
    void SwingSkirt(const PlayerMotion& motion, std::vector<Affine>& turns);
    /// UNITS: m/s: the pace of gait `i` on a stair (ClipGait::StairSpeed); 0: no traveller, or no such gait.
    float PlayerStairSpeed(int i, float stair, float going) const { return playerGait.StairSpeed(static_cast<std::size_t>(i), stair, going); }
    /// The cooked traveller stands with its feet at `feet`, facing `yaw` (the body's heading: the model
    /// faces its +Z, as yaw 0 does), in every prop state; `shown` false hides it (first person). Nothing when no
    /// traveller was read.
    void PlacePlayerSkin(const Vec3& feet, float yaw, bool shown);
    /// Whether she wears her mother's camera and its strap: not before the tin box is open (docs/DESIGN.md 5.1).
    void WearCamera(bool worn);
    /// A line of --play's `trace`: the frame, the feet and the heading of the body, its speed, the motion shown and the gait's
    /// phase, then the place in the world of each joint of kTraced as drawn, the springs too. The first line names the columns.
    void TracePlayer(std::FILE* out, int frame, const Vec3& feet, float yaw, float speed) const;
    /// UNITS: metres, world: the traveller's right (or `left`) fist as posed now, standing at `feet` and facing `yaw`. False, `out`
    /// unchanged, with no traveller or no such joint.
    bool PlayerHand(const Vec3& feet, float yaw, bool right, Vec3& out) const;
    /// The same for what hangs from her closed right fist: the place inside its fingers, wherever the wrist is bent to.
    bool PlayerGrip(const Vec3& feet, float yaw, Vec3& out) const;

    /// The steps below in turn; false when the device or the town could not be made.
    bool Init(const Window& window, const Config& config, int adapter);
    /// The device, the renderer's parts and what they read of the config.
    bool InitDevice(const Window& window, const Config& config, int adapter);
    /// The town for the renderer: its lamps, its batches, the art's occlusion, the plants, the grass, the ground, the shore.
    bool BakeTown(const Config& config);
    /// --skin-test and --skin-file; nothing without them.
    void LoadTestFigure();
    /// The traveller's cooked character, or the test figure in its place; then its motion.
    void LoadTraveller(const Config& config);
    /// Its clips (`travellerFile` with .dla) and [motion]; without clips it stands in the base pose.
    void LoadTravellerMotion(const Config& config, const std::string& travellerFile);
    /// The other people: data/cast.tsv; placeholders without it.
    void LoadCast();
    /// WHY this order: every object must be released before Device::Shutdown reports leaks.
    void Shutdown();
    /// A new device, made from nothing. What the models remember (scenery, ripple, wireframe) is kept; the level of
    /// detail goes back to [models] segments.
    bool Recover(const Window& window, const Config& config, int adapter);
};

} // namespace dl
