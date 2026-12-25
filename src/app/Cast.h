// Cast.h - the people drawn as models (docs/DESIGN.md 6.7, 12.2): which there are is data/cast.tsv, where they stand comes each frame.
// Seats: a person stands in up to three moments at once, each in its own prop state, as during a switch two moments are on the
//        screen. So a model has three seats in the world and one for the photos (Models::Shown). The seats share the model and its
//        buffers on the GPU; each has a pose, springs, a skirt and a face of its own.
// Order: the clip, the head toward Nagi, the eyes, the springs, the skirt over the legs: as the traveller's (app/Gpu.cpp), without
//        what only a body that is steered needs.
// Acts:  a loop is a few seconds of standing; now and then a round of it gives way to a small act keyed to leave it and come back
//        (data/motion/<person>.toml, [move.stand_1]), when cast::ActClock says so.
#pragma once

#include "app/ClipChange.h"
#include "render/Attention.h"
#include "render/CharacterFace.h"
#include "render/CharacterGaze.h"
#include "render/Models.h"
#include "render/SkinClip.h"
#include "render/SkinModel.h"
#include "render/Skirt.h"
#include "render/SpringBones.h"
#include "scene/CastList.h"
#include "scene/Talk.h"

#include <array>
#include <deque>
#include <functional>
#include <initializer_list>
#include <string>
#include <vector>

namespace dl
{

class Cast
{
  public:
    /// Reads the models of `members` and gives them to the GPU; those whose file is not there are left out, and the log names them.
    /// The seats before it are forgotten (a new device).
    void Init(Models& models, const std::vector<cast::Member>& members);

    /// Whether `name` is drawn as a model.
    bool Has(const std::string& name) const;

    /// Who stands between the camera at `eye` and Nagi's head at `her` is drawn in part; `follows` false: the camera is not behind her,
    /// everybody is whole. Call it after Place.
    void ClearView(Models& models, const Vec3& eye, const Vec3& her, bool follows, float dt);

    /// The wet of everybody in the world (render/Wet.h): `rain` (0 .. 1) falls on whom `roofed` finds in the open. `anew`: the
    /// moment has changed, and each is as if they had stood there all along. Call it after Place.
    void Soak(Models& models, float rain, const std::function<bool(const Vec3&)>& roofed, bool anew, float dt);

    /// Where the feet of `p` are drawn: the place of the list, moved on by the steps a keyed scene has taken since. Call it after Place.
    Vec3 FeetOf(const cast::Placed& p);

    /// The people of this frame that have a model take their seats, and the seats nobody took are empty. `seenFrom`: the eyes
    /// that a turned head looks at. `now`: the prop states on the screen; a seat of another moment keeps its pose.
    void Place(Models& models, const std::vector<cast::Placed>& people, const Vec3& seenFrom, unsigned now, float dt);

    /// The same for the picture of a photo, on the seat of the photos.
    void PlaceInPhoto(Models& models, const std::vector<cast::Placed>& people, const Vec3& seenFrom);

    /// The face of the line `name` says in this frame; it falls back to none when Place has shown it.
    void Say(const std::string& name, talk::Face face);

  private:
    static constexpr std::size_t kWorldSeats = 3;
    static constexpr std::size_t kPhotoSeat = kWorldSeats;

    /// The loop a figure is in, or the small act played once in place of a round of it.
    struct Playing
    {
        const SkinClip* loop = nullptr;
        float cycle = 0.0f;            ///< 0 .. 1 of the loop
        const SkinClip* act = nullptr; ///< it starts and ends in the pose of the loop at 0
        float actSeconds = 0.0f;       ///< UNITS: seconds since the act began

        /// By the metres walked and the time; true when a round of a loop that goes nowhere is over.
        bool MoveOn(float metres, float dt);
        ClipPose Pose(std::size_t joints) const;
    };

    struct Seat
    {
        int index = -1; ///< its number in Models
        bool taken = false;
        bool posed = false;
        Vec3 feet{};
        float yaw = 0.0f;
        ClipChange<Playing> plays;
        cast::ActClock acts;
        float speed = 0.0f; ///< UNITS: m/s over the ground, smoothed
        std::string scene;         ///< cast::Placed::scene of the last pose
        float sceneSeconds = 0.0f; ///< UNITS: seconds since it began
        float seen = 1.0f;         ///< of the pixels, eased (cast::SeenShare)
        float wet = -1.0f;         ///< render/Wet.h; under 0: not known, they have just come
        float wetBefore = 0.0f;    ///< in the moment before this one, for the other half of a ripple
        Vec3 root{};               ///< the feet, moved on by the steps the scene has taken
        std::vector<Affine> skin;
        SpringBones springs;
        Skirt skirt;
        HeadLook look;
        CharacterGaze gaze;
        CharacterFace face;
    };
    struct Actor
    {
        std::vector<std::string> names; ///< of the figures that share the file: one model on the GPU, up to kWorldSeats of them at a time
        std::string file;
        bool open = false; ///< cast::Member::open
        std::string glad;  ///< cast::Member::glad
        float gladness = 0.0f;
        SkinModel model;
        SkirtMesh skirt; ///< no vertices: the springs swing it
        std::vector<SkinClip> clips;
        int hips = -1;
        talk::Face said = talk::Face::Neutral;
        bool talks = false; ///< a line of theirs was on the screen in the last frame drawn
        std::array<Seat, kWorldSeats + 1> seats;
    };

    Actor* Find(const std::string& name);
    static const SkinClip* ClipFor(const Actor& actor, std::initializer_list<const char*> names);
    /// Begins one of the acts of the loop (stand_1, stand_2 ..; for who listens listen_1 .., where they have any), when it is time for one.
    static void MaybeAct(const Actor& actor, Seat& seat, bool listens);
    /// The pose of `p.scene`, and seat.root moved by its steps; false when the figure has no such clip.
    static bool PoseScene(const Actor& actor, Seat& seat, const cast::Placed& p, ClipPose& pose);
    void Pose(Models& models, Actor& actor, Seat& seat, const cast::Placed& p, const Vec3& seenFrom, float dt);

    std::deque<Actor> m_actors; ///< WHY a deque: a face and a gaze borrow from the model beside them, which must not move
    double m_ms = 0.0; ///< UNITS: milliseconds of the CPU since the last line of the log, for m_posed figures
    int m_posed = 0;
    std::vector<float> m_moves; ///< the sum of a face's moves, kept so that a frame allocates nothing
};

} // namespace dl
