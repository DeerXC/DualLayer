#pragma once

// MotionGraph.h - what the figure may show and what leads from one motion to another, read from a table
//                 (data/motion/player.graph). Plain data: no Direct3D, no clips (tests/test_motiongraph.cpp).
// WHY a table: every state used to be a case of a switch, with its clip, its clock and its conditions in five places of
//          the code; a second stop (for the other foot) meant changing all five. Here a motion is one line and so is
//          every way into it, the order of the lines is the order of precedence, and the code only walks the table.
// Nodes:   a motion shown: a clip (or none: the gaits are made of several) and the clock that
//          finds its frame, with what goes with it (the foot IK, the leg stood on afterwards, the phase it ends at).
// Edges:   from some nodes (or any) to one, with a fade and conditions on named numbers of the body (GraphValue). Every
//          frame the first edge out of the present node whose conditions all hold is taken.
#include <array>
#include <string>
#include <vector>

namespace dl
{

/// How the frame of a node's clip is found (render/ClipStates.cpp).
enum class MotionClock
{
    Gait,    ///< no clip of its own: the paces, by the metres moved (ClipGait)
    Travel,  ///< the frame whose travel is the metres moved since the node began
    Brake,   ///< the frame with as far to go as the body has to its stop; by time once it stands
    Time,
    Loop,    ///< by time, round and round
    Climb,   ///< as far through as the body is on its way up a ledge
    Air,     ///< by the seconds off the ground, then the fall as the body comes down
};

/// The numbers a condition can ask for, by the names the table uses (kGraphValueNames).
enum class GraphValue
{
    Grounded, Jumping, Clambering, Hanging, Ledge, Back, Shift, Done, Fits, Air, Land, Speed, Last, Wish, Stance, Foot, Behind, Quarter, Count
};

using GraphValues = std::array<float, static_cast<std::size_t>(GraphValue::Count)>;

struct MotionNode
{
    std::string name;
    std::string clip;          ///< empty: none
    MotionClock clock = MotionClock::Gait;
    bool ik = true;            ///< the foot IK sets the feet on the ground
    bool dip = false;          ///< the hips sink by the landing's weight
    int stance = -1;           ///< the leg stood on afterwards: 0 left, 1 right, -1 as before
    bool hands[2] = {false, false}; ///< the left and the right hand hold the ledge's edge (render/HandHold.h)
    float letGo = 1.0f;        ///< 0 .. 1: how far through the climb they let go of it
    float phase = -1.0f;       ///< 0 .. 1: the gait's phase at the clip's end; below 0: none
};

struct MotionCondition
{
    enum class Op { Less, AtLeast, Equal };
    GraphValue value = GraphValue::Grounded;
    Op op = Op::Equal;
    float than = 0.0f;
};

struct MotionEdge
{
    std::vector<int> from;     ///< nodes; empty: any but `to`
    int to = 0;
    float fade = 0.15f;        ///< UNITS: seconds
    std::vector<MotionCondition> conditions;
};

class MotionGraph
{
public:
    /// Reads the table; false, with the line and what is wrong with it in `error`, for a word it does not know, a node
    /// named twice, or an edge to or from a node that is not there (nodes and groups come before what uses them).
    bool Parse(const std::string& text, std::string& error);
    bool Read(const std::string& path, std::string& error);

    const std::vector<MotionNode>& Nodes() const { return m_nodes; }
    const std::vector<MotionEdge>& Edges() const { return m_edges; }
    int Find(const std::string& name) const; ///< -1: none

    /// The first edge from node `at` whose conditions hold; nullptr: stay. `fits` and `done` differ from edge to edge
    /// or node to node, so `values` is asked for each edge: values(edge) gives the numbers as that edge sees them.
    template <typename Values>
    const MotionEdge* Next(int at, const Values& values) const
    {
        for (const MotionEdge& e : m_edges)
        {
            if (Leaves(e, at) && Holds(e, values(e)))
            {
                return &e;
            }
        }
        return nullptr;
    }

private:
    struct Group
    {
        std::string name;
        std::vector<int> nodes;
    };
    /// Adds the nodes of "NAME,NAME.." (nodes or groups) to `out`; false, with the name, for one that is not there.
    bool Members(const std::string& names, std::vector<int>& out, std::string& why) const;
    static bool Leaves(const MotionEdge& e, int at);
    static bool Holds(const MotionEdge& e, const GraphValues& values);

    std::vector<MotionNode> m_nodes;
    std::vector<Group> m_groups; ///< names for several nodes, to shorten the edges
    std::vector<MotionEdge> m_edges;
};

} // namespace dl
