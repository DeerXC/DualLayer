// test_camera.cpp - tests of the camera maths and of the height at which the third-person camera holds its eye (no
// window, no GPU).
// The follow camera's framing (scene/FollowCamera.h): the head at 56 % of the frame from the top, and a camera pulled in
// by a wall to 1.5 m that swings up and widens shows the figure whole, where without it the feet are out of the frame;
// the wheel's distance is held to its range, and the lens narrows and the head rises as the camera comes close.
// The framed shot (scene/FramedShot.h): it eases in and out without a jump, holds its pose, turns the short way round,
// and a turn of the mouse hands the view back at once.
#include "check.h"
#include "scene/Camera.h"
#include "scene/EyeFollow.h"
#include "scene/FollowCamera.h"
#include "scene/FramedShot.h"
#include "scene/Picture.h"

#include <cmath>
#include <cstdio>
#include <initializer_list>
#include <limits>

namespace
{

bool Near(float a, float b, float eps = 1e-3f)
{
    return std::fabs(a - b) <= eps;
}

float Length(const dl::Vec3& v)
{
    return std::sqrt(v.x * v.x + v.y * v.y + v.z * v.z);
}

/// Runs the camera for `seconds` with the same input every frame (frames of 0.05 s).
void Run(dl::Camera& camera, const dl::CameraInput& input, float seconds)
{
    const int frames = static_cast<int>(seconds / 0.05f + 0.5f);
    for (int i = 0; i < frames; ++i)
    {
        camera.Update(input, 0.05f);
    }
}

void TestStart()
{
    dl::Camera c;
    CHECK(Near(c.Position().x, 0.0f) && Near(c.Position().y, 0.0f) && Near(c.Position().z, -3.0f));
    CHECK(Near(c.Forward().x, 0.0f) && Near(c.Forward().y, 0.0f) && Near(c.Forward().z, 1.0f)); // looks along +Z
    CHECK(Near(c.Right().x, 1.0f) && Near(c.Right().y, 0.0f) && Near(c.Right().z, 0.0f));       // right is +X
}

void TestMove()
{
    dl::Camera c;
    dl::CameraInput in;
    in.moveForward = 1.0f;
    Run(c, in, 1.0f); // 3 m/s for 1 s: from z = -3 to z = 0
    CHECK(Near(c.Position().z, 0.0f) && Near(c.Position().x, 0.0f));

    c.Reset();
    in = dl::CameraInput{};
    in.moveRight = 1.0f;
    Run(c, in, 1.0f);
    CHECK(Near(c.Position().x, 3.0f) && Near(c.Position().z, -3.0f));

    c.Reset();
    in = dl::CameraInput{};
    in.moveUp = -1.0f;
    Run(c, in, 1.0f);
    CHECK(Near(c.Position().y, -3.0f));

    // Space and E both lift (the same input, +1), Shift asks for a boost: 4 times the speed, never more than kMaxBoost,
    // never less than 1,
    // and a bad number is no boost
    c.Reset();
    in = dl::CameraInput{};
    in.moveUp = 1.0f;
    in.boost = 4.0f;
    Run(c, in, 1.0f);
    CHECK(Near(c.Position().y, 12.0f));
    for (const float b : {0.2f, 0.0f, -3.0f, std::nanf(""), 1.0e9f})
    {
        c.Reset();
        in = dl::CameraInput{};
        in.moveForward = 1.0f;
        in.boost = b;
        Run(c, in, 1.0f);
        const float expect = std::isfinite(b) ? std::fmax(1.0f, std::fmin(b, dl::Camera::kMaxBoost)) : 1.0f;
        CHECK(Near(c.Position().z, -3.0f + 3.0f * expect));
    }
    in = dl::CameraInput{};
    in.moveForward = 1.0f;
    in.moveUp = 1.0f;
    in.boost = 4.0f;
    c.Reset();
    Run(c, in, 1.0f); // diagonal and boosted: normalised first, then boosted
    CHECK(Near(std::sqrt(c.Position().y * c.Position().y + (c.Position().z + 3.0f) * (c.Position().z + 3.0f)), 12.0f));

    // two keys at once are not faster than one
    c.Reset();
    in = dl::CameraInput{};
    in.moveForward = 1.0f;
    in.moveRight = 1.0f;
    Run(c, in, 1.0f);
    const dl::Vec3 p = c.Position();
    CHECK(Near(std::sqrt(p.x * p.x + (p.z + 3.0f) * (p.z + 3.0f)), 3.0f));

    // opposite keys cancel (the keyboard code gives forward = +1 - 1 = 0)
    c.Reset();
    in = dl::CameraInput{};
    Run(c, in, 1.0f);
    CHECK(Near(c.Position().z, -3.0f));

    // the speed is a setting
    c.Reset();
    c.SetSettings(dl::Camera::Settings{6.0f, 1.5f});
    in = dl::CameraInput{};
    in.moveRight = 1.0f;
    Run(c, in, 1.0f);
    CHECK(Near(c.Position().x, 6.0f));
}

void TestTurn()
{
    dl::Camera c;
    dl::CameraInput in;
    in.lookRight = 1.0f;
    Run(c, in, 1.0f); // 1.5 rad/s for 1 s
    CHECK(Near(c.Yaw(), 1.5f));
    CHECK(c.Forward().x > 0.9f); // turned toward +X: to the right

    // facing +X: forward is +X and "right" is -Z (left-handed, Y up)
    c.SetPose(dl::Vec3{0, 0, 0}, 1.5707963f, 0.0f);
    CHECK(Near(c.Forward().x, 1.0f) && Near(c.Forward().z, 0.0f));
    CHECK(Near(c.Right().x, 0.0f) && Near(c.Right().z, -1.0f));
    in = dl::CameraInput{};
    in.moveForward = 1.0f;
    Run(c, in, 1.0f);
    CHECK(Near(c.Position().x, 3.0f) && Near(c.Position().z, 0.0f)); // W walks along the new forward
}

void TestPitch()
{
    dl::Camera c;
    dl::CameraInput in;
    in.lookUp = 1.0f;
    Run(c, in, 10.0f);                                    // much longer than needed
    CHECK(Near(c.Pitch(), dl::Camera::kMaxPitch, 1e-5f)); // stops at 89 degrees
    CHECK(c.Forward().y < 1.0f && Near(Length(c.Forward()), 1.0f));
    CHECK(Near(Length(c.Right()), 1.0f));
    in.lookUp = -1.0f;
    Run(c, in, 20.0f);
    CHECK(Near(c.Pitch(), -dl::Camera::kMaxPitch, 1e-5f));
}

void TestPoseAndSafety()
{
    dl::Camera c;
    c.SetPose(dl::Vec3{1, 2, 3}, 7.0f, 5.0f);
    CHECK(Near(c.Yaw(), 7.0f - 6.2831853f)); // 7 rad wrapped into [-pi, pi)
    CHECK(Near(c.Pitch(), dl::Camera::kMaxPitch, 1e-5f));
    c.SetPose(dl::Vec3{}, -4.0f, 0.0f);
    CHECK(Near(c.Yaw(), -4.0f + 6.2831853f));

    // a huge frame time is limited to 0.1 s: 3 m/s * 0.1 s = 0.3 m
    c.Reset();
    dl::CameraInput in;
    in.moveForward = 1.0f;
    c.Update(in, 10.0f);
    CHECK(Near(c.Position().z, -3.0f + 0.3f));

    // zero, negative and NaN frame times do nothing
    c.Reset();
    c.Update(in, 0.0f);
    c.Update(in, -1.0f);
    c.Update(in, std::numeric_limits<float>::quiet_NaN());
    CHECK(Near(c.Position().z, -3.0f));

    c.SetPose(dl::Vec3{5, 5, 5}, 1.0f, 1.0f);
    c.Reset();
    CHECK(Near(c.Position().z, -3.0f) && Near(c.Yaw(), 0.0f) && Near(c.Pitch(), 0.0f));
}

/// What the view turns round trails her level steps: softly at a start and a stop, never far, never past her, and at once in a teleport.
void TestGroundFollow()
{
    using dl::town::GroundFollow;
    const float dt = 1.0f / 60.0f;
    GroundFollow g;
    g.Reset(0.0f, 0.0f);
    float x = 0.0f;
    float before = 0.0f;
    for (int i = 0; i < 60; ++i) // a jog from standing
    {
        x += 4.4f * dt;
        g.Update(x, 0.0f, dt);
        CHECK(g.X() >= before && g.X() <= x && x - g.X() <= GroundFollow::kMost + 1e-4f);
        before = g.X();
    }
    CHECK(x - g.X() > 0.2f && x - g.X() < 0.36f);
    for (int i = 0; i < 30; ++i) // she stops: half a second later it is with her, and it has not gone past
    {
        g.Update(x, 0.0f, dt);
        CHECK(g.X() <= x + 1e-5f);
    }
    CHECK(Near(g.X(), x, 0.005f));
    g.Update(x + 20.0f, 5.0f, dt); // a teleport
    CHECK(Near(g.X(), x + 20.0f, 1e-4f) && Near(g.Z(), 5.0f, 1e-4f));
    g.Update(std::numeric_limits<float>::quiet_NaN(), 0.0f, dt);
    g.Update(0.0f, 0.0f, -1.0f);
    CHECK(Near(g.X(), x + 20.0f, 1e-4f));
}

/// The third-person eye follows a fall with a lag (scene/EyeFollow.h): the figure goes down in the picture and the
/// landing is seen, stairs are followed closely, and a teleport is followed at once.
void TestEyeFollow()
{
    using dl::town::EyeFollow;
    const float dt = 1.0f / 60.0f;
    {
        EyeFollow e; // standing: nothing moves
        e.Reset(1.55f);
        for (int i = 0; i < 60; ++i)
        {
            e.Update(1.55f, true, dt);
        }
        CHECK(Near(e.Held(), 1.55f, 1e-5f));
    }
    {
        // a fall of 3 m at 34 m/s^2: the held eye stays over the body, at most 0.8 m; after the landing it settles in
        // half a second
        EyeFollow e;
        const float floor = 1.55f;
        float body = floor + 3.0f;
        e.Reset(body);
        float v = 0.0f;
        float worst = 0.0f;
        bool landed = false;
        int landedAt = -1;
        float settled = -1.0f;
        for (int i = 0; i < 120; ++i)
        {
            if (!landed)
            {
                v -= 34.0f * dt;
                body += v * dt;
                if (body <= floor)
                {
                    body = floor;
                    landed = true;
                    landedAt = i;
                }
            }
            const float held = e.Update(body, landed, dt);
            CHECK(held >= body - 1e-4f);
            worst = std::fmax(worst, held - body);
            if (landed && settled < 0.0f && std::fabs(held - body) < 0.02f)
            {
                settled = static_cast<float>(i - landedAt) * dt; // seconds after the landing
            }
        }
        std::printf("  eye over a fall: at most %.2f m over the body's\n", static_cast<double>(worst));
        CHECK(worst > 0.25f && worst <= EyeFollow::kMaxLagDown + 1e-4f);
        CHECK(settled > 0.0f && settled < 0.5f);
        CHECK(Near(e.Held(), 1.55f, 0.005f));
    }
    {
        // a long fall: the lag is bounded, the figure never leaves the picture
        EyeFollow e;
        e.Reset(11.55f);
        float body = 11.55f;
        float v = 0.0f;
        float worst = 0.0f;
        for (int i = 0; i < 90 && body > 1.55f; ++i)
        {
            v -= 34.4f * dt;
            body += v * dt;
            worst = std::fmax(worst, e.Update(body, false, dt) - body);
        }
        CHECK(worst <= EyeFollow::kMaxLagDown + 1e-4f);
    }
    {
        // stairs: a rise of 0.3 m on the ground is followed within a few frames
        EyeFollow e;
        e.Reset(1.55f);
        for (int i = 0; i < 6; ++i)
        {
            e.Update(1.85f, true, dt);
        }
        CHECK(Near(e.Held(), 1.85f, 0.06f));
    }
    {
        // a teleport (a return to the last safe place) is followed at once; a nonsense input changes nothing
        EyeFollow e;
        e.Reset(1.55f);
        e.Update(30.0f, true, dt);
        CHECK(Near(e.Held(), 30.0f, 1e-5f));
        e.Update(std::numeric_limits<float>::quiet_NaN(), true, dt);
        CHECK(Near(e.Held(), 30.0f, 1e-5f));
        e.Update(30.0f, true, 0.0f);
        e.Update(30.0f, true, -1.0f);
        CHECK(Near(e.Held(), 30.0f, 1e-5f));
    }
}
/// Where `p` is in the picture of a follow camera `boom` metres from its centre (lifted over `pivot`), as a part of the
/// frame's height from the top (0 top, 1 bottom). The camera looks along yaw 0.
float FromTop(const dl::follow::Settings& s, const dl::Vec3& pivot, float pitch, float boom, float fovDeg, const dl::Vec3& p)
{
    const dl::Vec3 f = dl::follow::Forward(0.0f, pitch);
    const dl::Vec3 u{0.0f, std::cos(pitch), -std::sin(pitch)}; // up in the picture, for yaw 0
    const float lift = dl::follow::Lift(s, boom, fovDeg);
    const dl::Vec3 camera{pivot.x - f.x * boom, pivot.y + lift - f.y * boom, pivot.z - f.z * boom};
    const dl::Vec3 d{p.x - camera.x, p.y - camera.y, p.z - camera.z};
    const float depth = d.x * f.x + d.y * f.y + d.z * f.z;
    const float up = d.x * u.x + d.y * u.y + d.z * u.z;
    const float y = up / depth / std::tan(0.5f * fovDeg * 0.017453292f); // -1 bottom .. 1 top
    return 0.5f - 0.5f * y;
}

void TestFollow()
{
    using namespace dl;
    const follow::Settings s;
    const Vec3 pivot{0.0f, 1.35f, 0.0f}; // the middle of the head over feet at 0 (eye 1.55, pivot 0.20 under it)
    const Vec3 feet{0.0f, 0.0f, 0.0f};
    {
        // nothing in the way at the distance a run starts with: the head where HeadBelow puts it, the feet in the frame
        const float rest = follow::RestFovDeg(s);
        CHECK(Near(follow::Pull(s, s.distance), 0.0f) && Near(follow::FovDeg(s, 0.0f), rest));
        CHECK(Near(follow::ViewPitch(s, -0.15f, 0.0f), -0.15f));
        const float head = FromTop(s, pivot, -0.15f, s.distance, rest, pivot);
        std::printf("  at %.1f m, lens %.1f: the head at %.3f of the frame from the top\n", static_cast<double>(s.distance),
                    static_cast<double>(rest), static_cast<double>(head));
        CHECK(Near(head, 0.5f + follow::HeadBelow(s), 0.01f));
        CHECK(FromTop(s, pivot, -0.15f, s.distance, rest, feet) < 1.0f);
    }
    {
        // a wall pulls the camera in from 4 m to 1.5 m: swung up and widened, the figure is whole; held level at the
        // resting lens, the feet would be out of the frame (the figure cut at the hips at the cliff view, 2026-12-11)
        follow::Settings at4 = s;
        at4.distance = 4.0f;
        const float boom = 1.5f;
        const float pull = follow::Pull(at4, boom);
        const float fov = follow::FovDeg(at4, pull);
        const float pitch = follow::ViewPitch(at4, -0.15f, pull);
        const float rest = follow::RestFovDeg(at4);
        CHECK(fov > rest && fov < at4.pulledFovDeg && pitch < -0.15f);
        const float feetAt = FromTop(at4, pivot, pitch, boom, fov, feet);
        const float headTop = FromTop(at4, pivot, pitch, boom, fov, Vec3{0.0f, 1.62f, 0.0f});
        const float levelFeet = FromTop(at4, pivot, -0.15f, boom, rest, feet);
        std::printf("  pulled to 1.5 m: lens %.1f, pitch %.2f, head top %.2f, feet %.2f (level: %.2f)\n",
                    static_cast<double>(fov), static_cast<double>(pitch), static_cast<double>(headTop),
                    static_cast<double>(feetAt), static_cast<double>(levelFeet));
        CHECK(headTop > 0.0f && feetAt < 1.0f && levelFeet > 1.0f);
        // pulled all the way in, the swing and the lens are whole and the pitch is never under the lowest
        CHECK(Near(follow::FovDeg(at4, follow::Pull(at4, 0.0f)), at4.pulledFovDeg));
        CHECK(Near(follow::ViewPitch(at4, at4.pitchMin, 1.0f), at4.pitchMin));
    }
}

/// Looking up (scene/FollowCamera.h OrbitPitch, LooksUp): the view goes on to nearly straight up, the eye stays over the ground.
void TestLookUp()
{
    using namespace dl;
    const follow::Settings s;
    CHECK(s.pitchMax > 1.3f && s.pitchMax < Camera::kMaxPitch);
    CHECK(follow::OrbitPitch(-0.5f) == -0.5f && follow::LooksUp(-0.5f) == 0.0f);
    CHECK(follow::LooksUp(follow::kOrbitUp) == 0.0f && Near(follow::LooksUp(s.pitchMax), 1.0f, 0.03f));
    float swung = -10.0f;
    for (float pitch = s.pitchMin; pitch <= s.pitchMax; pitch += 0.01f)
    {
        const float eye = 1.35f + follow::Lift(s, s.distance, s.fovDeg) - s.distance * std::sin(follow::OrbitPitch(pitch));
        CHECK(eye > 0.35f); // over feet at 0, more than the ball of the camera
        // with the largest swing of a wall a mouse that goes up never turns the view down
        const float view = pitch - 1.48f * (1.0f - follow::LooksUp(pitch));
        CHECK(view > swung);
        swung = view;
    }
}

/// The wheel's distance (scene/FollowCamera.h Zoom, RestFovDeg): a notch forward is a step closer, held between the near
/// and the far end; toward the near end the lens narrows and the head rises, and a closer camera shows the figure larger.
void TestZoom()
{
    using namespace dl;
    const follow::Settings s;
    CHECK(Near(follow::Zoom(s, 3.0f, 1.0f), 3.0f - s.wheelStep) && Near(follow::Zoom(s, 3.0f, -2.0f), 3.0f + 2.0f * s.wheelStep));
    CHECK(Near(follow::Zoom(s, 3.0f, 100.0f), s.nearDistance) && Near(follow::Zoom(s, 3.0f, -100.0f), s.farDistance));
    CHECK(Near(follow::Zoom(s, s.nearDistance - 1.0f, 0.0f), s.nearDistance)); // a distance off the range comes back
    // the wheel moves the camera only in the orbit with no paper open; elsewhere its notches are dropped, and the lens
    // away from the orbit is fovDeg whatever the distance
    CHECK(follow::WheelTaken(2.0f, true, false) == 2.0f && follow::WheelTaken(2.0f, true, true) == 0.0f);
    CHECK(follow::WheelTaken(2.0f, false, false) == 0.0f);
    follow::Settings close = s;
    close.distance = s.nearDistance;
    CHECK(Near(follow::FreeFovDeg(close), s.fovDeg) && !Near(follow::RestFovDeg(close), s.fovDeg));
    // the settings held as the config's reader holds them: a near end that is not a number takes the default, so the
    // far end, the distances and the lens stay numbers; values out of range come to their ends
    follow::Settings asked;
    asked.nearDistance = std::nanf("");
    asked.fovDeg = std::nanf("");
    asked.distance = 30.0f;
    const follow::Settings held = follow::Held(asked, 40.0f, 100.0f);
    CHECK(Near(held.nearDistance, s.nearDistance) && Near(held.fovDeg, s.fovDeg) && Near(held.distance, held.farDistance));
    CHECK(std::isfinite(follow::RestFovDeg(held)) && std::isfinite(follow::Zoom(held, 3.0f, 1.0f)));
    follow::Settings narrow;
    narrow.nearFovDeg = 10.0f;
    CHECK(Near(follow::Held(narrow, 40.0f, 100.0f).nearFovDeg, 40.0f));
    // the far end (as the config's reader and the menu's bar take it): never closer than kMinSpan past the near end,
    // never past kFarthest, and a far end that is not a number is the default's
    CHECK(Near(follow::FarEnd(3.0f, 3.0f), 3.0f + follow::kMinSpan) && Near(follow::FarEnd(1.5f, 20.0f), follow::kFarthest));
    CHECK(Near(follow::FarEnd(1.5f, 4.0f), 4.0f) && Near(follow::FarEnd(1.5f, std::nanf("")), 5.0f));
    // the lens: nearFovDeg near, fovDeg at fullDistance, a straight line between, fovDeg beyond
    follow::Settings at = s;
    at.distance = s.nearDistance;
    CHECK(Near(follow::RestFovDeg(at), s.nearFovDeg));
    at.distance = s.fullDistance;
    CHECK(Near(follow::RestFovDeg(at), s.fovDeg));
    at.distance = 0.5f * (s.nearDistance + s.fullDistance);
    CHECK(Near(follow::RestFovDeg(at), 0.5f * (s.nearFovDeg + s.fovDeg)));
    at.distance = s.farDistance + 3.0f;
    CHECK(Near(follow::RestFovDeg(at), s.fovDeg));
    // her height in the picture (head top 1.62 m to the feet), as a part of the frame, at each end and at the start
    const Vec3 pivot{0.0f, 1.35f, 0.0f};
    float last = 10.0f;
    for (float d : {s.nearDistance, s.distance, 4.0f, s.farDistance})
    {
        at.distance = d;
        const float lens = follow::RestFovDeg(at);
        const float top = FromTop(at, pivot, -0.15f, d, lens, Vec3{0.0f, 1.62f, 0.0f});
        const float bottom = FromTop(at, pivot, -0.15f, d, lens, Vec3{0.0f, 0.0f, 0.0f});
        std::printf("  at %.2f m, lens %.1f: head top %.2f, feet %.2f, her height %.2f of the frame\n",
                    static_cast<double>(d), static_cast<double>(lens), static_cast<double>(top),
                    static_cast<double>(bottom), static_cast<double>(bottom - top));
        CHECK(top > 0.0f);           // the head is in the picture at every distance
        CHECK(bottom - top < last);  // farther is smaller
        CHECK(Near(FromTop(at, pivot, -0.15f, d, lens, pivot), 0.5f + follow::HeadBelow(at), 0.01f));
        last = bottom - top;
    }
    // the head sits higher near (more of her body under it) and at 56 % from fullDistance out, as before the wheel
    at.distance = s.nearDistance;
    CHECK(Near(FromTop(at, pivot, -0.15f, at.distance, follow::RestFovDeg(at), pivot), 0.38f, 0.01f));
    at.distance = s.farDistance;
    CHECK(Near(FromTop(at, pivot, -0.15f, at.distance, follow::RestFovDeg(at), pivot), 0.56f, 0.01f));
}
/// E is the shot's while it has the picture, and hers from the first moment of the way back, however long that is.
void TestHoldsKeys()
{
    for (const float away : {1.0f, 50.0f}) // UNITS: metres from her to the shot
    {
        const dl::CameraPose follow{{0.0f, 2.0f, 0.0f}, 0.0f, 0.0f};
        dl::FramedShot shot;
        CHECK(!shot.Holds());
        shot.Start({{away, 2.0f, 0.0f}, 0.0f, 0.0f, 2.0f}, 0.0f, 2.0f, 0.6f);
        shot.View(follow);
        CHECK(shot.Holds());
        float holds = 0.0f;
        float back = 0.0f;
        for (; shot.Active() && holds + back < 60.0f; shot.Update(0.01f), shot.View(follow))
        {
            CHECK(shot.Holds() != shot.GoesBack());
            (shot.Holds() ? holds : back) += 0.01f;
        }
        CHECK(Near(holds, 2.0f, 0.05f) && back >= 0.59f && (away < 10.0f || back > 5.0f) && !shot.Holds());
    }
}

} // namespace

void TestFramedShot()
{
    using dl::CameraPose;
    // LookAt: from the origin at a point 10 m along +Z and 10 m up: yaw 0, pitch 45 degrees
    const CameraPose up = dl::LookAt({0.0f, 0.0f, 0.0f}, {0.0f, 10.0f, 10.0f});
    CHECK(Near(up.yaw, 0.0f) && Near(up.pitch, 0.7854f));
    // Mix turns the short way: from yaw 3.0 to -3.0 is 0.28 rad through pi, not 6 rad back through 0
    const CameraPose a{{0.0f, 0.0f, 0.0f}, 3.0f, 0.0f};
    const CameraPose b{{10.0f, 0.0f, 0.0f}, -3.0f, 0.0f};
    const CameraPose half = dl::Mix(a, b, 0.5f);
    CHECK(Near(half.eye.x, 5.0f) && Near(std::fabs(half.yaw), 3.1416f, 1e-2f));
    // the shot: 2 s in, 2 s held, 2 s out; no weight before, the whole pose while held, back to the follow pose after
    dl::FramedShot shot;
    CHECK(!shot.Active() && Near(shot.Weight(), 0.0f));
    shot.Start(b, 2.0f, 2.0f, 2.0f);
    shot.View(a);
    CHECK(shot.Active() && Near(shot.Weight(), 0.0f));
    float last = 0.0f;
    float biggestStep = 0.0f;
    for (int i = 0; i < 40; ++i) // easing in: the weight only grows, in small steps (no jump at the start)
    {
        shot.Update(0.05f);
        biggestStep = std::fmax(biggestStep, shot.Weight() - last);
        CHECK(shot.Weight() >= last);
        last = shot.Weight();
    }
    CHECK(Near(shot.Weight(), 1.0f) && biggestStep < 0.08f);
    shot.Update(1.5f);
    const CameraPose held = shot.View(a);
    CHECK(Near(held.eye.x, 10.0f) && Near(std::remainder(held.yaw + 3.0f, 6.2831853f), 0.0f)); // -3.0 reached the short way (as 3.283)
    shot.Update(1.0f); // into the ease out
    CHECK(shot.Active() && shot.Weight() < 1.0f);
    shot.Update(1.6f);
    CHECK(!shot.Active() && Near(shot.View(a).eye.x, 0.0f));
    // a scene that puts her elsewhere hands it back at once, held or not
    shot.Start(b, 1.0f, 5.0f, 1.0f);
    shot.Update(2.0f);
    shot.HandBack();
    CHECK(!shot.Active() && Near(shot.View(a).yaw, 3.0f));
    // a look from close, 1.2 m along +Z: her body goes while she stands in the view or at the eye, and stays beside and behind it
    const CameraPose near = dl::LookAt({0.0f, 1.1f, 0.0f}, {0.0f, 0.5f, 1.2f});
    shot.Start(near, 0.5f, 2.0f, 0.5f);
    CHECK(!shot.HidesHer({0.0f, 0.0f, 0.5f})); // not before the eye has left hers
    shot.Update(1.0f);
    CHECK(shot.HidesHer({0.1f, 0.0f, 0.0f}) && shot.HidesHer({-0.3f, 0.0f, 0.8f}));
    CHECK(!shot.HidesHer({0.8f, 0.0f, 0.6f}) && !shot.HidesHer({0.0f, 0.0f, -0.7f}));
    // the next shot over it begins with no weight, and the picture is the old one still
    CHECK(!shot.Coming());
    shot.View(a);
    shot.Start(near, 0.5f, 2.0f, 0.5f);
    CHECK(shot.Coming() && Near(shot.Weight(), 0.0f));
    shot.Update(1.0f);
    CHECK(!shot.Coming());
    shot.HandBack();
    // a scene's picture has her in it on purpose, before the studio's door, in the darkroom
    shot.Start(near, 0.0f, 2.0f, 0.0f);
    shot.KeepHer();
    shot.Update(0.02f);
    CHECK(shot.KeepsHer() && Near(shot.Weight(), 1.0f) && !shot.HidesHer({0.1f, 0.0f, 0.0f}));
    shot.HandBack();
    CHECK(!shot.KeepsHer());
    shot.Start(near, 0.0f, 2.0f, 0.0f); // the next one has to ask for it again
    shot.Update(0.02f);
    CHECK(!shot.KeepsHer() && shot.HidesHer({0.1f, 0.0f, 0.0f}));
    shot.HandBack();
}

/// The fastest the eye and the view go between two pictures, 60 a second, until the shot is over or `seconds` have passed.
void Fastest(dl::FramedShot& shot, const dl::CameraPose& follow, dl::CameraPose& last, float& eye, float& turn, float seconds = 60.0f)
{
    for (float t = 0.0f; t < seconds && shot.Active(); t += 1.0f / 60.0f)
    {
        shot.Update(1.0f / 60.0f);
        const dl::CameraPose now = shot.View(follow);
        eye = std::fmax(eye, 60.0f * std::hypot(now.eye.x - last.eye.x, now.eye.y - last.eye.y, now.eye.z - last.eye.z));
        turn = std::fmax(turn, 60.0f * dl::view::Between(last.yaw, last.pitch, now.yaw, now.pitch));
        last = now;
    }
}

/// However short the time asked for: no way of a shot turns the view faster than the player's own is turned, nor lets the eye fly.
void TestShotPace()
{
    const dl::CameraPose follow{{0.0f, 2.0f, 0.0f}, 0.0f, 0.0f};
    for (const float yaw : {0.3f, 1.6f, 3.0f, -2.5f})
    {
        for (const float away : {0.5f, 3.0f, 20.0f})
        {
            dl::FramedShot shot;
            float eye = 0.0f;
            float turn = 0.0f;
            dl::CameraPose last = follow;
            shot.Start({{away, 2.0f, 0.0f}, yaw, -0.5f, 2.0f}, 0.1f, 1.0f, 0.1f);
            last = shot.View(follow);
            CHECK(Near(last.yaw, 0.0f) && Near(last.eye.x, 0.0f)); // from the picture of now
            Fastest(shot, follow, last, eye, turn);
            CHECK(!shot.Active() && Near(last.eye.x, 0.0f, 0.02f) && Near(last.yaw, 0.0f, 0.02f));
            CHECK(turn < 1.02f * dl::view::kMost && eye < 1.02f * dl::FramedShot::kFastest && turn > 0.0f);
        }
    }
}

/// The player breaks a shot off, on its way and while held, begun from play or over another shot: the eye goes back from the picture on the screen,
/// and the view stays turned as it is.
void TestShotRelease()
{
    for (const bool chained : {false, true})
    {
        for (const float at : {0.2f, 0.7f, 2.0f})
        {
            dl::CameraPose follow{{0.0f, 2.0f, 0.0f}, 0.0f, 0.0f};
            dl::FramedShot shot;
            dl::CameraPose last = shot.View(follow);
            float eye = 0.0f;
            float turn = 0.0f;
            if (chained)
            {
                shot.Start({{2.0f, 2.0f, 0.0f}, 0.8f, 0.0f, 2.0f}, 0.5f, 9.0f, 0.5f);
                shot.View(follow);
                Fastest(shot, follow, last, eye, turn, 2.0f);
            }
            shot.Start({{3.0f, 3.0f, 1.0f}, 1.4f, -0.4f, 2.0f}, 0.6f, 9.0f, 0.6f);
            shot.View(follow);
            Fastest(shot, follow, last, eye, turn, at);
            const dl::CameraPose shown = shot.Last();
            follow.yaw = shown.yaw;
            follow.pitch = shown.pitch;
            shot.Release(follow);
            CHECK(shot.GoesBack() && Near(shot.View(follow).yaw, shown.yaw) && Near(shot.Last().eye.x, shown.eye.x));
            shot.Update(0.1f);
            const float weight = shot.Weight();
            shot.Release(follow); // the hand still moves: it does not start over
            CHECK(Near(shot.Weight(), weight));
            eye = turn = 0.0f;
            last = shot.View(follow);
            Fastest(shot, follow, last, eye, turn);
            CHECK(!shot.Active() && turn < 0.01f && eye < 1.02f * dl::FramedShot::kFastest && Near(last.eye.x, 0.0f, 0.02f));
        }
    }
}

// In a talk the view stands beside the line of the two: far enough off it from either end, on the side it was on.
void TestBeside()
{
    using dl::follow::BesideYaw;
    CHECK(Near(BesideYaw(0.1f, 0.0f, 0.7f), 0.7f) && Near(BesideYaw(-0.1f, 0.0f, 0.7f), -0.7f));
    CHECK(Near(BesideYaw(1.2f, 0.0f, 0.7f), 1.2f)); // beside them already: nothing turns
    CHECK(Near(BesideYaw(3.0f, 0.0f, 0.7f), 3.1415927f - 0.7f)); // from the other end, behind the other one
    CHECK(Near(std::remainder(BesideYaw(-3.1f, 3.1f, 0.7f) - 3.8f, 6.2831853f), 0.0f)); // across the seam of the circle
}

// E is offered only what the picture shows: half a person past its edge still counts, what is behind the camera never.
void TestPicture()
{
    dl::scene::Picture p;
    CHECK(p.Holds({0.0f, 0.0f, -9.0f})); // no camera known yet: everything is seen
    p.fovDeg = 90.0f;                    // as wide as it is deep on each side
    CHECK(p.Holds({0.0f, 0.0f, 3.0f}) && p.Holds({2.9f, 0.0f, 3.0f}) && p.Holds({-3.2f, 0.0f, 3.0f}));
    CHECK(!p.Holds({3.4f, 0.0f, 3.0f}) && !p.Holds({0.0f, 0.0f, -0.1f}));
    CHECK(p.Holds({0.0f, -9.0f, 3.0f})); // under the frame: not asked
    p.yaw = 1.5707963f;                  // looks along +X now
    CHECK(p.Holds({3.0f, 0.0f, 0.0f}) && !p.Holds({0.0f, 0.0f, 3.0f}));
    p.pitch = -0.9f; // from above, a thing under the camera and a little behind it is ahead of the picture's plane
    CHECK(p.Holds({-0.5f, -3.0f, 0.0f}));
    // whom E goes to: she looks at one two metres off, with a crate at her side that is nearer to her
    p = {{0.0f, 0.0f, -3.0f}, 3.1f, 0.0f, 60.0f, 1.6f};
    CHECK(p.OffMiddle({0.0f, 0.0f, -5.0f}) < p.OffMiddle({0.8f, 0.0f, -4.0f}));
    CHECK(std::fabs(p.OffMiddle({0.1f, 0.0f, -4.0f}) - p.OffMiddle({0.1f, 7.0f, -4.0f})) < 0.0001f); // the height does not count
    p.yaw = -3.1f; // the same view past the seam of the angle
    CHECK(p.OffMiddle({0.0f, 0.0f, -5.0f}) < 0.05f);
    // where a point stands in the picture: straight ahead the middle, half a picture's slope aside its edge
    p = {{1.0f, 2.0f, 3.0f}, 0.0f, 0.0f, 90.0f, 2.0f};
    float x = 0.0f;
    float y = 0.0f;
    CHECK(p.Project({1.0f, 2.0f, 7.0f}, x, y) && Near(x, 0.5f) && Near(y, 0.5f));
    CHECK(p.Project({9.0f, 2.0f, 7.0f}, x, y) && Near(x, 1.0f) && Near(y, 0.5f));
    CHECK(p.Project({1.0f, 6.0f, 7.0f}, x, y) && Near(x, 0.5f) && Near(y, 0.0f)); // up is toward 0
    CHECK(!p.Project({1.0f, 2.0f, 2.0f}, x, y));
    // turned and tilted: a point along the view stays in the middle
    p.yaw = 0.8f;
    p.pitch = -0.4f;
    const float level = 5.0f * std::cos(p.pitch);
    CHECK(p.Project({1.0f + level * std::sin(p.yaw), 2.0f + 5.0f * std::sin(p.pitch), 3.0f + level * std::cos(p.yaw)}, x, y) && Near(x, 0.5f) && Near(y, 0.5f));
}

int main()
{
    TestStart();
    TestMove();
    TestTurn();
    TestPitch();
    TestPoseAndSafety();
    TestEyeFollow();
    TestGroundFollow();
    TestFollow();
    TestLookUp();
    TestZoom();
    TestBeside();
    TestPicture();
    TestFramedShot();
    TestShotPace();
    TestShotRelease();
    TestHoldsKeys();
    std::printf("%d checks passed, %d failed\n", g_passed, g_failed);
    return g_failed == 0 ? 0 : 1;
}
