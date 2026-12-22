// MotionGraph.cpp - the table of motions and the ways between them (render/MotionGraph.h).
#include "render/MotionGraph.h"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iterator>
#include <sstream>

namespace dl
{

namespace
{

constexpr std::array<const char*, static_cast<std::size_t>(GraphValue::Count)> kGraphValueNames = {
    "grounded", "jumping", "clambering", "hanging", "ledge", "back", "shift", "done", "fits", "air", "land", "speed", "last", "wish",
    "stance",   "foot",    "behind",     "quarter"};
constexpr std::array<const char*, 7> kClockNames = {"gait", "travel", "brake", "time", "loop", "climb", "air"}; // MotionClock

template <std::size_t N>
int IndexOf(const std::array<const char*, N>& names, const std::string& name)
{
    for (std::size_t i = 0; i < N; ++i)
    {
        if (name == names[i])
        {
            return static_cast<int>(i);
        }
    }
    return -1;
}

bool Number(const std::string& text, float& out)
{
    char* end = nullptr;
    out = std::strtof(text.c_str(), &end);
    return !text.empty() && end == text.c_str() + text.size() && std::isfinite(out);
}

// "name=value" into its two parts.
bool Split(const std::string& word, std::string& name, std::string& value)
{
    const std::size_t at = word.find('=');
    if (at == std::string::npos)
    {
        return false;
    }
    name = word.substr(0, at);
    value = word.substr(at + 1);
    return true;
}

bool ReadNode(std::istringstream& words, MotionNode& node, std::string& why)
{
    words >> node.name;
    for (std::string word, name, value; words >> word;)
    {
        float number = 0.0f;
        const bool split = Split(word, name, value);
        const bool numeric = Number(value, number);
        if (split && name == "clip")
        {
            node.clip = value == "-" ? "" : value;
        }
        else if (split && name == "clock" && IndexOf(kClockNames, value) >= 0)
        {
            node.clock = static_cast<MotionClock>(IndexOf(kClockNames, value));
        }
        else if (split && name == "ik" && numeric)
        {
            node.ik = number != 0.0f;
        }
        else if (split && name == "dip" && numeric)
        {
            node.dip = number != 0.0f;
        }
        else if (split && name == "hands" && (value == "l" || value == "r" || value == "lr"))
        {
            node.hands[0] = value != "r";
            node.hands[1] = value != "l";
        }
        else if (split && name == "letgo" && numeric && number >= 0.0f && number <= 1.0f)
        {
            node.letGo = number;
        }
        else if (split && name == "phase" && numeric && number >= 0.0f && number <= 1.0f)
        {
            node.phase = number;
        }
        else if (split && name == "stance" && (value == "l" || value == "r"))
        {
            node.stance = value == "r" ? 1 : 0;
        }
        else
        {
            why = "what is '" + word + "'?";
            return false;
        }
    }
    const bool needsClip = node.clock != MotionClock::Gait;
    if (node.name.empty() || needsClip == node.clip.empty())
    {
        why = node.name.empty() ? "a node needs a name" : needsClip ? "this clock needs a clip" : "this clock takes no clip";
        return false;
    }
    return true;
}

bool ReadCondition(const std::string& word, MotionCondition& c)
{
    const std::size_t at = word.find_first_of("<>=");
    if (at == std::string::npos)
    {
        return false;
    }
    const int value = IndexOf(kGraphValueNames, word.substr(0, at));
    const bool atLeast = word.compare(at, 2, ">=") == 0;
    if (value < 0 || (word[at] == '>' && !atLeast) || !Number(word.substr(at + (atLeast ? 2 : 1)), c.than))
    {
        return false;
    }
    c.value = static_cast<GraphValue>(value);
    c.op = atLeast ? MotionCondition::Op::AtLeast
                   : word[at] == '<' ? MotionCondition::Op::Less : MotionCondition::Op::Equal;
    return true;
}

} // namespace

bool MotionGraph::Parse(const std::string& text, std::string& error)
{
    MotionGraph read;
    std::istringstream lines(text);
    int number = 0;
    std::string why;
    for (std::string line; std::getline(lines, line);)
    {
        ++number;
        std::istringstream words(line.substr(0, line.find('#')));
        std::string kind;
        if (!(words >> kind))
        {
            continue; // an empty line or a comment
        }
        if (kind == "node")
        {
            MotionNode node;
            if (ReadNode(words, node, why))
            {
                if (read.Find(node.name) < 0)
                {
                    read.m_nodes.push_back(std::move(node));
                    continue;
                }
                why = "a second node '" + node.name + "'";
            }
        }
        else if (kind == "group")
        {
            Group group;
            std::string names;
            words >> group.name >> names;
            if (read.Members(names, group.nodes, why))
            {
                read.m_groups.push_back(std::move(group));
                continue;
            }
        }
        else if (kind == "edge")
        {
            MotionEdge edge;
            std::string from;
            std::string to;
            words >> from >> to;
            edge.to = read.Find(to);
            why = edge.to < 0 ? "no node '" + to + "'" : "";
            if (why.empty() && from != "*")
            {
                read.Members(from, edge.from, why);
            }
            for (std::string word; why.empty() && words >> word;)
            {
                MotionCondition c;
                if (word.compare(0, 5, "fade=") == 0 && Number(word.substr(5), edge.fade) && edge.fade >= 0.0f)
                {
                    continue;
                }
                if (ReadCondition(word, c))
                {
                    edge.conditions.push_back(c);
                    continue;
                }
                why = "what is '" + word + "'?";
            }
            if (why.empty())
            {
                read.m_edges.push_back(std::move(edge));
                continue;
            }
        }
        else
        {
            why = "a line starts with node, group or edge, not '" + kind + "'";
        }
        error = "line " + std::to_string(number) + ": " + why;
        return false;
    }
    if (read.m_nodes.empty())
    {
        error = "no node";
        return false;
    }
    *this = std::move(read);
    return true;
}

bool MotionGraph::Read(const std::string& path, std::string& error)
{
    std::ifstream file(path, std::ios::binary);
    if (!file)
    {
        error = path + ": cannot be opened";
        return false;
    }
    const std::string text((std::istreambuf_iterator<char>(file)), std::istreambuf_iterator<char>());
    if (!Parse(text, error))
    {
        error = path + ": " + error;
        return false;
    }
    return true;
}

int MotionGraph::Find(const std::string& name) const
{
    for (std::size_t i = 0; i < m_nodes.size(); ++i)
    {
        if (m_nodes[i].name == name)
        {
            return static_cast<int>(i);
        }
    }
    return -1;
}

bool MotionGraph::Members(const std::string& names, std::vector<int>& out, std::string& why) const
{
    std::istringstream list(names);
    for (std::string name; std::getline(list, name, ',');)
    {
        const auto group = std::find_if(m_groups.begin(), m_groups.end(), [&](const Group& g) { return g.name == name; });
        const int node = Find(name);
        if (group != m_groups.end())
        {
            out.insert(out.end(), group->nodes.begin(), group->nodes.end());
        }
        else if (node >= 0)
        {
            out.push_back(node);
        }
        else
        {
            why = "no node '" + name + "'";
            return false;
        }
    }
    if (out.empty())
    {
        why = "no nodes named";
    }
    return !out.empty();
}

bool MotionGraph::Leaves(const MotionEdge& e, int at)
{
    return e.to != at && (e.from.empty() || std::find(e.from.begin(), e.from.end(), at) != e.from.end());
}

bool MotionGraph::Holds(const MotionEdge& e, const GraphValues& values)
{
    return std::all_of(e.conditions.begin(), e.conditions.end(), [&](const MotionCondition& c) {
        const float v = values[static_cast<std::size_t>(c.value)];
        return c.op == MotionCondition::Op::Less      ? v < c.than
               : c.op == MotionCondition::Op::AtLeast ? v >= c.than
                                                      : v == c.than;
    });
}

} // namespace dl
