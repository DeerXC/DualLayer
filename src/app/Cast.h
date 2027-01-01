// Cast.h - the people drawn as models (docs/DESIGN.md 6.7, 12.2): which there are is data/cast.tsv, where they stand comes each frame.
// Seats: a person stands in up to three moments at once, each in its own prop state, as during a switch two moments are on the
//        screen. So a model has three seats in the world and one for the photos (Models::Shown). The seats share the model and its
//        buffers on the GPU; each has a pose, springs, a skirt and a face of its own.
// Order: the clip, the head toward Nagi, the eyes, the springs, the skirt over the legs: as the traveller's (app/Gpu.cpp), without
//        what only a body that is steered needs.
// Clothes: a person with rows in data/outfits.tsv is another model in another place. Of the models of one person only
//        the one that is worn is in the video memory (Models::TakeOutSkinnedModel), and two for the seconds of a ripple between two places
//        with different clothes, when both are on the screen. The other's vertices, clips and pictures stay in the main memory, so that
//        it is back within the frame. The face, the skin and the hair are one picture for all her clothes and stay where they are.
// Acts:  over the loop of their idle people do small things, alone or in twos (app/CastPlay.h). Who begins something that concerns
//        others is found here, where all of them are known, and theirs is owed to them.
#pragma once

#include "app/CastPlay.h"
#include "render/Attention.h"
#include "render/CharacterFace.h"
#include "render/CharacterGaze.h"
#include "render/FootIk.h"
#include "render/HeldThings.h"
#include "render/HoldPose.h"
#include "render/Models.h"
#include "render/SkinModel.h"
#include "render/Skirt.h"
#include "render/Sleeve.h"
#include "render/SpringBones.h"
#include "scene/CastList.h"
#include "scene/Talk.h"

#include <array>
#include <deque>
#include <functional>
#include <initializer_list>
#include <map>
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

    /// The figure `name` has something in the hands in its loop `does`.
    bool Uses(const std::string& name, const std::string& does) const;

    /// Gives `p` the clothes of data/outfits.tsv for row `which` of `place`; their own model where there is no row, or no such model.
    void Clothe(cast::Placed& p, const std::string& place, const std::string& which) const;

    /// The figure `name` was on the screen as when Place last had them; `name` itself before that.
    std::string WornBy(const std::string& name) const;

    /// Who stands between the camera at `eye` and Nagi's head at `her` is drawn in part; `follows` false: the camera is not behind her,
    /// everybody is whole. Call it after Place.
    void ClearView(Models& models, const Vec3& eye, const Vec3& her, bool follows, float dt);

    /// The wet of everybody in the world (render/Wet.h): `rain` (0 .. 1) falls on whom `roofed` finds in the open. `anew`: the
    /// moment has changed, and each is as if they had stood there all along. Call it after Place.
    void Soak(Models& models, float rain, const std::function<bool(const Vec3&)>& roofed, bool anew, float dt);

    /// Where the feet of `p` are drawn: the place of the list, moved on by the steps a keyed scene has taken since. Call it after Place.
    Vec3 FeetOf(const cast::Placed& p);

    /// `p` wears what the wind takes along (cast::Placed::air).
    bool Feels(const cast::Placed& p)
    {
        const Actor* actor = Find(p);
        return actor != nullptr && actor->sleeves.vertexCount > 0;
    }

    /// The people of this frame that have a model take their seats, and the seats nobody took are empty. `seenFrom`: the eyes
    /// that a turned head looks at. `now`: the prop states on the screen; a seat of another moment keeps its pose.
    /// `camera`: where the picture is taken from (cast::Lives).
    void Place(Models& models, const std::vector<cast::Placed>& people, const Vec3& seenFrom, const Vec3& camera, unsigned now, float dt);

    /// The same for the picture of a photo, on the seat of the photos. False: wide sleeves do not hang still yet, and the picture waits; it is
    /// then called again in the next frame with the same people and `goesOn`.
    bool PlaceInPhoto(Models& models, const std::vector<cast::Placed>& people, const Vec3& seenFrom, bool goesOn);

    /// The face of the line `name` says in this frame; it falls back to none when Place has shown it.
    void Say(const std::string& name, talk::Face face);

  private:
    static constexpr std::size_t kWorldSeats = 3;
    static constexpr std::size_t kPhotoSeat = kWorldSeats;

    /// How much of a figure is moved: one far off that walks has no springs, no skirt and no face of its own.
    enum class Detail
    {
        Whole,
        Body
    };
    struct Seat
    {
        Detail detail = Detail::Whole;
        int index = -1; ///< its number in Models
        bool taken = false;
        bool posed = false;
        Vec3 feet{};
        float yaw = 0.0f;
        CastPlay play;
        HoldPose hold; ///< the arms round what they carry
        FootIk tread;  ///< on the way of a round: a foot that stands keeps its place, and a turn on the spot is stepped
        float treads = 0.0f; ///< 0 .. 1, eased: how much of it is on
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
        Sleeves sleeves;
        bool spread = false; ///< the sleeves come to hang over several frames (Sleeves::Update): seen from far off, or in no picture yet
        std::vector<float> cloth; ///< what both draw, as one run (Models::SetSkinnedCloth)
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
        SleeveMesh sleeves; ///< no vertices: she has no wide sleeves
        std::vector<SkinClip> clips;
        std::vector<held::Thing> things; ///< what they carry on their rounds
        int hips = -1;
        talk::Face said = talk::Face::Neutral;
        std::string wearer = {}; ///< who has other clothes than this, "": nobody. It is then in the video memory while it is worn (Hold)
        bool held = true;     ///< it is there now
        int sincePhoto = cast::kPhotoKeeps + 1; ///< UNITS: frames since a photo was drawn with it (cast::ClothesLeave)
        bool talks = false; ///< a line of theirs was on the screen in the last frame drawn
        std::array<Seat, kWorldSeats + 1> seats;
    };

    Actor* Find(const std::string& name);
    Actor* Find(const cast::Placed& p)
    {
        return Find(p.wears.empty() ? p.name : p.wears);
    }
    /// The model of `actor` in the video memory, or out of it.
    static void Hold(Models& models, Actor& actor, bool worn);
    static const SkinClip* Named(const Actor& actor, const std::string& name); ///< nullptr: there is none
    static const SkinClip* ClipFor(const Actor& actor, std::initializer_list<const char*> names);
    /// One of the people of a frame, on their seat.
    struct Here
    {
        Actor* actor = nullptr;
        Seat* seat = nullptr;
        cast::Placed p;
        Vec3 nagi{};                    ///< her eyes
        const Vec3* singer = nullptr;   ///< whom they listen to (cast::HeardBy)
        const Here* other = nullptr;    ///< who stands with them (data/company.tsv)
        cast::Rest rest;
    };
    /// What a head turns to: the point, how far round from the body, and whether it looks at all.
    struct Look
    {
        Vec3 at{};
        float turn = 0.0f; ///< UNITS: radians, positive to the right
        bool on = false;
    };

    /// Fills m_here from `people`: their seats (cast::SeatsOf), whom they hear and who stands with them.
    void SeatAll(const std::vector<cast::Placed>& people, const Vec3& seenFrom);
    /// What `h` has begun is told to those it concerns.
    void Tell(const Here& h, CastPlay::Begun begun);
    static Look LookOf(const Here& h);
    /// The pose of `p.scene`, and seat.root moved by its steps; false when the figure has no such clip.
    static bool PoseScene(const Actor& actor, Seat& seat, const cast::Placed& p, ClipPose& pose);
    /// The pose of this frame, on the GPU; what they began in it.
    /// What the figure carries, has laid down or has in a loop, on the palette of this frame.
    static void ShowHands(const Actor& actor, Seat& seat, const cast::Placed& p, const Affine& placed);
    CastPlay::Begun Pose(Models& models, const Here& h, Detail detail, float dt);
    /// Which arms the figure lays round what it carries.
    static Holds HoldsOf(const Here& h);
    /// Where the seat is and what it plays, up to this frame; the metres they moved.
    static float Arrive(const Here& h, float dt);
    /// The skirt, the sleeves and the face over the pose. Wide sleeves turn the arms of it (render/Sleeve.h).
    void Dress(Models& models, const Here& h, const Affine& placed, float dt);
    /// The sleeves over the skirt and the arms, the hair over them, and all of the cloth to the GPU once they hang (Sleeves::Settled); true then.
    static bool HangSleeves(Models& models, const Actor& actor, Seat& seat, const Affine& placed, const Vec3& air, float dt);

    std::deque<Actor> m_actors; ///< WHY a deque: a face and a gaze borrow from the model beside them, which must not move
    double m_ms = 0.0; ///< UNITS: milliseconds of the CPU since the last line of the log, for m_posed figures
    int m_posed = 0;
    std::vector<cast::Company> m_company;
    std::vector<cast::Outfit> m_outfits;
    std::map<std::string, std::string> m_worn; ///< the figure of each person with rows in m_outfits, when last on the screen
    std::vector<Here> m_here;   ///< of this frame
    std::vector<float> m_moves; ///< the sum of a face's moves, kept so that a frame allocates nothing
};

} // namespace dl
