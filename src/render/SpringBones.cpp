// SpringBones.cpp - the swing of the spring bones (see SpringBones.h for the formula).

#include "render/SpringBones.h"

#include <algorithm>
#include <climits>
#include <cmath>
#include <numeric>

namespace dl
{
namespace
{

struct V3
{
    float x = 0.0f;
    float y = 0.0f;
    float z = 0.0f;
};

V3 Of(const float p[3])
{
    return {p[0], p[1], p[2]};
}

V3 operator+(V3 a, V3 b)
{
    return {a.x + b.x, a.y + b.y, a.z + b.z};
}

V3 operator-(V3 a, V3 b)
{
    return {a.x - b.x, a.y - b.y, a.z - b.z};
}

V3 operator*(V3 a, float s)
{
    return {a.x * s, a.y * s, a.z * s};
}

float Dot(V3 a, V3 b)
{
    return a.x * b.x + a.y * b.y + a.z * b.z;
}

V3 Cross(V3 a, V3 b)
{
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}

float Length(V3 a)
{
    return std::sqrt(Dot(a, a));
}

/// `a` made `length` long; a vector too short to have a direction stays as it is.
V3 WithLength(V3 a, float length)
{
    const float now = Length(a);
    return now > 1.0e-6f ? a * (length / now) : a;
}

V3 Place(const Affine& a)
{
    return {a.m[3][0], a.m[3][1], a.m[3][2]};
}

V3 Transform(const Affine& a, V3 p)
{
    const float in[3] = {p.x, p.y, p.z};
    float out[3];
    TransformPoint(a, in, out);
    return Of(out);
}

/// The point of the segment a .. b nearest to p.
V3 NearestOnSegment(V3 p, V3 a, V3 b)
{
    const V3 ab = b - a;
    const float lengthSq = Dot(ab, ab);
    const float t = lengthSq > 1.0e-12f ? std::clamp(Dot(p - a, ab) / lengthSq, 0.0f, 1.0f) : 0.0f;
    return a + ab * t;
}

/// `tail`, a point at `length` from `head` inside the ball round `centre` of radius `reach`, moved to the nearest point
/// at `length` from `head` outside the ball. The two spheres meet in a circle, in the plane square to the line from
/// the head to the centre at `a` from the head (a = (length^2 - reach^2 + d^2) / 2d, d the distance between the two),
/// of radius sqrt(length^2 - a^2); the nearest point of that circle is toward the tail seen along the line. (The
/// spec pushes the tail out of the ball and then back to its length along the bone, which can end inside again.)
V3 OutOfBall(V3 head, float length, V3 centre, float reach, V3 tail)
{
    const V3 line = centre - head;
    const float d = Length(line);
    if (d < 1.0e-6f)
    {
        return tail; // the joint at the ball's centre: no way out is shorter than another
    }
    const V3 n = line * (1.0f / d);
    if (d + length <= reach)
    {
        return head - n * length; // the bone cannot leave the ball: it points straight away from its centre
    }
    const float a = (length * length - reach * reach + d * d) / (2.0f * d);
    const float radius = std::sqrt(std::max(length * length - a * a, 0.0f));
    const V3 middle = head + n * a;
    V3 side = tail - middle;
    side = side - n * Dot(side, n); // seen along the line
    if (Length(side) < 1.0e-6f)
    {
        // the tail on the line itself: any side will do; one square to the line
        side = std::fabs(n.y) < 0.9f ? Cross(n, V3{0.0f, 1.0f, 0.0f}) : Cross(n, V3{1.0f, 0.0f, 0.0f});
    }
    return middle + WithLength(side, radius);
}

/// The shortest turn that takes the direction `from` to `to` (both unit), as a row-vector matrix: Rodrigues round
/// their cross product (RotationAxis). Opposite directions have no single shortest turn: there the bone is drawn at
/// rest for that step while the tail is kept, and a step later the two are no longer exactly opposite.
Affine TurnFromTo(V3 from, V3 to)
{
    const V3 axis = Cross(from, to);
    const float sine = Length(axis);
    const float cosine = std::clamp(Dot(from, to), -1.0f, 1.0f);
    if (sine < 1.0e-6f)
    {
        return Affine{};
    }
    const float k[3] = {axis.x / sine, axis.y / sine, axis.z / sine};
    return RotationAxis(k, std::atan2(sine, cosine));
}

/// The springs' fixed step (Update): VRM's formula carries a step's motion less the drag, so steps of another length
/// swing a chain otherwise (at 240 steps a second a skirt settled twice as fast as at 60); 60 a second is the rate the
/// authoring tools show it at.
constexpr float kStepSeconds = 1.0f / 60.0f;

constexpr float kFeels = 0.04f;   // UNITS: seconds the body's speed is smoothed over (SpringBones.h, The body's way). TUNE: 0.02 hard .. 0.08 dull
constexpr float kPushMost = 30.0f; // UNITS: m/s^2: more than this is a jump of the place, not a stop

/// How many rounds a tail is pushed out of a chain's colliders (Update). Four leave it under half a millimetre inside
/// a capsule in random trials of capsules and bones, where one push left it up to 6 cm inside. Between two balls that
/// overlap so deeply that the way out of each lies inside the other, the rounds end with the tail inside one of them.
constexpr int kColliderRounds = 4;

/// `a` and `b` blended entry by entry, `t` 0 giving `a` and 1 `b`. Two turns a frame apart differ by a few degrees,
/// and their blend is a turn to within a fraction of a percent (it shortens by about the square of the angle over 8).
Affine Blend(const Affine& a, const Affine& b, float t)
{
    Affine out;
    for (int r = 0; r < 4; ++r)
    {
        for (int c = 0; c < 3; ++c)
        {
            out.m[r][c] = a.m[r][c] + (b.m[r][c] - a.m[r][c]) * t;
        }
    }
    return out;
}

} // namespace

/// The bone `v` brought into the cone of `most` radians round the unit direction `axis`, its length kept. Up to kConeFree of it the bone
/// is free, past that it nears the edge more and more slowly: stopped dead at the edge, every lock hung there in the same line.
constexpr float kConeFree = 0.6f;
V3 InCone(const V3& v, const V3& axis, float most)
{
    const float length = Length(v);
    const float along = Dot(v, axis);
    const float begin = kConeFree * most;
    if (most > 3.14f || along >= length * std::cos(begin)) // no limit set (SkinSpringJoint), or inside the free part
    {
        return v;
    }
    const V3 aside = v - axis * along;
    const float off = Length(aside);
    if (off < 1.0e-6f * length)
    {
        return axis * length; // straight against the axis: no side to go back by
    }
    const float room = most - begin;
    const float held = begin + room * (1.0f - std::exp(-(std::atan2(off, along) - begin) / room));
    return axis * (length * std::cos(held)) + aside * (length * std::sin(held) / off);
}

void SpringBones::Update(const SkinModel& model, std::vector<Affine>& turns, const Affine& world, float dt, float heading)
{
    if (model.springs.empty())
    {
        return;
    }
    turns.resize(model.joints.size()); // a missing turn is the identity, as SkinMatrices reads it
    dt = std::clamp(dt, 0.0f, 1.0f / 30.0f);

    // the joints a chain reads (`reads`) in the world for the pose as animated, and later as swung so far, at a time within the frame: the
    // turns and the place blended from the last frame's (as drawn) to this one's by `along`, 0 at the frame's start
    // and 1 at its end. Within a chain a spring joint's own entry is made again below, from its parent's, before any
    // child of it is read; so the blend of a joint whose chain is not swung yet is never read
    std::vector<Affine> global(turns.size());
    std::vector<Affine> inModel(turns.size());
    std::vector<std::size_t> reads;
    Affine body = world; // the model's place at that time
    const float up[3] = {0.0f, 1.0f, 0.0f};
    const Affine shown = RotationAxis(up, heading);
    Affine seen; // the turn by `heading` at that time, round the feet, in the world
    const auto inWorld = [&](float along)
    {
        body = Blend(m_lastWorld, world, along);
        seen = Compose(Inverse(body), Compose(Blend(m_lastShown, shown, along), body));
        for (const std::size_t j : reads)
        {
            const SkinJoint& joint = model.joints[j];
            const Affine local = Compose(Blend(m_lastTurns[j], turns[j], along), joint.localBind);
            inModel[j] = joint.parent < 0 ? local : Compose(local, inModel[static_cast<std::size_t>(joint.parent)]);
            global[j] = Compose(inModel[j], body);
        }
    };
    // what a chain reads: its own joints, its centre, the joints of its colliders and the parents of all these; parents first, as the model's
    // joints are. WHY not the whole figure: a pose of 150 joints was made anew for each of 37 chains and each step, nearly all of the springs' time
    std::vector<char> read(turns.size());
    const auto findReads = [&](const SkinSpring& spring)
    {
        std::fill(read.begin(), read.end(), char{0});
        const auto take = [&](int joint)
        {
            for (int j = joint; j >= 0 && read[static_cast<std::size_t>(j)] == 0; j = model.joints[static_cast<std::size_t>(j)].parent)
            {
                read[static_cast<std::size_t>(j)] = 1;
            }
        };
        take(spring.centre);
        for (const SkinSpringJoint& joint : spring.joints)
        {
            take(joint.joint);
        }
        for (const int c : spring.colliders)
        {
            take(model.colliders[static_cast<std::size_t>(c)].joint);
        }
        reads.clear();
        for (std::size_t j = 0; j < read.size(); ++j)
        {
            if (read[j] != 0)
            {
                reads.push_back(j);
            }
        }
    };

    // the tails of each chain start at first[s]; the chains are swung parents first (by their first joint: the reader
    // keeps a parent before its children), so a chain that hangs from another's joint reads it swung
    std::vector<std::size_t> first(model.springs.size());
    std::size_t count = 0;
    for (std::size_t s = 0; s < model.springs.size(); ++s)
    {
        first[s] = count;
        count += model.springs[s].joints.size();
    }
    std::vector<std::size_t> order(model.springs.size());
    std::iota(order.begin(), order.end(), std::size_t{0});
    const auto top = [&model](std::size_t s)
    { return model.springs[s].joints.empty() ? INT_MAX : model.springs[s].joints[0].joint; };
    std::stable_sort(order.begin(), order.end(), [&top](std::size_t a, std::size_t b) { return top(a) < top(b); });
    const V3 place = Place(world);
    const bool jumped = Length(place - Of(m_lastPlace)) > teleportMetres;
    const bool fresh = m_tails.size() != count || jumped || m_lastTurns.size() != turns.size();
    if (fresh)
    {
        m_tails.assign(count, Tail{});
        m_lastTurns = turns; // no last frame to blend from: every step reads the body as it is now
        m_lastWorld = world;
        m_lastShown = shown;
    }
    // the body's speed and its change, as a speed of the feet and a turn round them
    const V3 feet = place;
    const float yaw = std::atan2(world.m[2][0], world.m[2][2]) + heading;
    float gains[4] = {}; // UNITS: m/s^2 and radians/s^2
    if (fresh)
    {
        std::fill(std::begin(m_speed), std::end(m_speed), 0.0f);
    }
    else if (dt > 0.0f)
    {
        const float went[4] = {place.x - m_lastPlace[0], place.y - m_lastPlace[1], place.z - m_lastPlace[2], std::remainder(yaw - m_lastYaw, 6.2831853f)};
        for (int k = 0; k < 4; ++k)
        {
            const float before = m_speed[k];
            m_speed[k] += (went[k] / dt - before) * (1.0f - std::exp(-dt / kFeels));
            gains[k] = (m_speed[k] - before) / dt;
        }
    }
    m_lastYaw = yaw;
    const auto rigid = [&feet](const float of[4], V3 at) { return V3{of[0] + of[3] * (at.z - feet.z), of[1], of[2] - of[3] * (at.x - feet.x)}; };
    const auto bodysPush = [&](const SkinSpring& spring, V3 at)
    {
        V3 felt = rigid(gains, at);
        felt = Length(felt) > kPushMost ? WithLength(felt, kPushMost) : felt;
        return felt * (-spring.carried * kStepSeconds * kStepSeconds) + (Of(wind) - rigid(m_speed, at)) * (spring.air * kStepSeconds);
    };
    m_lastPlace[0] = place.x;
    m_lastPlace[1] = place.y;
    m_lastPlace[2] = place.z;

    // as many fixed steps as this frame's time holds, what is left carried to the next frame. Step k (from 1) falls
    // k * kStepSeconds - startLeftover into the frame, and reads the body as it was then: one body for all the steps
    // of a 30 Hz frame would put the frame's whole motion into its first step. After the steps one more pass only
    // draws, with the body as it is now: each tail on its way to the next step, by the share of a step the time left
    // over holds (none at dt 0: the figure of --skin-test standing still). Drawn at the last step instead, a frame
    // between two steps (above 60 Hz) would tilt the bone under a tail standing still, then jump at the step
    const float startLeftover = m_leftover;
    m_leftover += dt;
    int steps = 0;
    while (m_leftover > kStepSeconds - 1.0e-6f) // the slack: four frames of 1/240 s add up to a step in floats
    {
        ++steps;
        m_leftover -= kStepSeconds;
    }
    m_leftover = std::max(m_leftover, 0.0f);
    bool broken = false;
    for (std::size_t n = 0; n < order.size(); ++n)
    {
        const SkinSpring& spring = model.springs[order[n]];
        findReads(spring);
        for (int pass = 0; pass <= steps; ++pass)
        {
            // the body at this step's time (the chains before this one swung: their children moved with them), and
            // how much of a step this pass makes: a whole one, or the drawing's share
            const bool drawing = pass == steps;
            const float stepEnd = static_cast<float>(pass + 1) * kStepSeconds - startLeftover;
            inWorld(drawing || dt <= 0.0f ? 1.0f : std::clamp(stepEnd / dt, 0.0f, 1.0f));
            const float share = drawing ? m_leftover / kStepSeconds : 1.0f;
            // the space the chain keeps its tails in (VRM's `center`): its centre joint at this step, so the motion of
            // that joint (VRoid's chains name the figure's root: walking, turning) gives no inertia; or the world
            const Affine toWorld = spring.centre >= 0 ? Compose(global[static_cast<std::size_t>(spring.centre)], seen) : Affine{};
            const Affine fromWorld = Inverse(toWorld);
            std::size_t at = first[order[n]];
            for (const SkinSpringJoint& sj : spring.joints)
            {
                Tail& tail = m_tails[at++];
                const std::size_t j = static_cast<std::size_t>(sj.joint);
                const SkinJoint& joint = model.joints[j];
                // the joint at rest in its parent as the parent is now (VRM: the spring's own animation is replaced)
                const Affine rest = joint.parent < 0
                                        ? Compose(joint.localBind, body)
                                        : Compose(joint.localBind, global[static_cast<std::size_t>(joint.parent)]);
                const V3 head = Place(rest);
                const V3 restTail = Transform(rest, Of(sj.tail));
                const float length = Length(restTail - head);
                if (length < 1.0e-5f)
                {
                    continue; // no bone to swing
                }
                if (fresh && pass == 0)
                {
                    const V3 kept = Transform(fromWorld, restTail);
                    tail.now[0] = tail.before[0] = kept.x;
                    tail.now[1] = tail.before[1] = kept.y;
                    tail.now[2] = tail.before[2] = kept.z;
                }
                const V3 now = Transform(toWorld, Of(tail.now));
                const V3 restDirection = (restTail - head) * (1.0f / length);
                // the formula of VRM 1.0 (SpringBones.h): inertia, stiffness, gravity (its direction in the world's
                // axes), times the pass's share of a step
                const V3 move = (now - Transform(toWorld, Of(tail.before))) * (1.0f - std::clamp(sj.drag, 0.0f, 1.0f)) +
                                restDirection * (sj.stiffness * kStepSeconds) +
                                Of(sj.gravityDir) * (sj.gravityPower * kStepSeconds) + (spring.centre >= 0 && dt > 0.0f ? bodysPush(spring, now) : V3{});
                V3 next = now + move * share;
                next = head + InCone(WithLength(next - head, length), restDirection, sj.swingMost);
                // out of the colliders: the tail's sphere (hitRadius) is pushed out of each ball, and out of a
                // capsule as out of the ball round the nearest point of its axis. One push can leave it inside: a
                // capsule further along its axis, or another collider that overlaps this one (the balls of an arm).
                // So the pushes go round all the chain's colliders again, until none holds the tail or the rounds
                // run out
                for (int round = 0; round < kColliderRounds; ++round)
                {
                    bool pushed = false;
                    for (int c : spring.colliders)
                    {
                        const SkinCollider& collider = model.colliders[static_cast<std::size_t>(c)];
                        const Affine& on = global[static_cast<std::size_t>(collider.joint)];
                        const V3 centre = Transform(on, Of(collider.offset));
                        const V3 nearest = collider.capsule
                                               ? NearestOnSegment(next, centre, Transform(on, Of(collider.tail)))
                                               : centre;
                        const float reach = collider.radius + sj.hitRadius;
                        const V3 away = next - nearest;
                        if (Dot(away, away) < reach * reach)
                        {
                            next = OutOfBall(head, length, nearest, reach, next);
                            pushed = true;
                        }
                    }
                    if (!pushed)
                    {
                        break;
                    }
                }
                if (!std::isfinite(next.x) || !std::isfinite(next.y) || !std::isfinite(next.z))
                {
                    broken = true; // a pose or a place not a number: this joint keeps its turn, and all start again
                    continue;
                }
                if (!drawing) // the drawing pass keeps the tails as the last step left them
                {
                    const V3 kept = Transform(fromWorld, next);
                    tail.before[0] = tail.now[0];
                    tail.before[1] = tail.now[1];
                    tail.before[2] = tail.now[2];
                    tail.now[0] = kept.x;
                    tail.now[1] = kept.y;
                    tail.now[2] = kept.z;
                }
                // the joint turns its bone from the rest direction to the tail: the new global is the rest one turned
                // about the joint (rest * turn, its place kept), and its own turn is what takes rest to it
                const V3 to = WithLength(next - head, 1.0f);
                Affine turned = Compose(rest, TurnFromTo(restDirection, to));
                turned.m[3][0] = head.x;
                turned.m[3][1] = head.y;
                turned.m[3][2] = head.z;
                turns[j] = Compose(turned, Inverse(rest));
                global[j] = turned;
            }
        }
    }
    if (broken)
    {
        m_tails.clear(); // the next frame sets every tail at rest: a tail that is not a number would never recover
    }
    m_lastTurns = turns;
    m_lastWorld = world;
    m_lastShown = shown;
}

} // namespace dl
