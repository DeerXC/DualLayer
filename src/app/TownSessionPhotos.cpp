// TownSessionPhotos.cpp - TownSession: the photos drawn from their spots as the world of their moment is now (docs/DESIGN.md 3.3,
// 3.13, 12.1).
// When:  one a frame. All of them at the start (under the title), after F5 and after a lost device; later, once she is back in
//        the night, those whose moment she changed (scene/PhotoQueue.h).
// What:  what stands in the moment: the things, the lines where they are tied, the people. Nagi and Sora are not in it: Sora took the
//        photo, and a line in Nagi's hand is still on its hook there.
// Lens:  the viewfinder's (scene/Viewfinder.h), cut to the square it frames, so a photo lies on the world exactly when she stands
//        where it was taken.
#include "app/TownSession.h"

#include "core/Log.h"
#include "render/Projection.h"
#include "render/StateGuard.h"
#include "scene/Lamps.h"
#include "scene/TownEffects.h"

#include <DirectXMath.h>

#include <cmath>
#include <vector>

namespace dl
{

void TownSession::StartPhotos()
{
    const std::vector<photo::Spot>& spots = m_scene.Spots().All();
    for (std::size_t i = 0; i < spots.size(); ++i)
    {
        m_gpu.overlay.SetPicture(photo::PictureName(spots[i].id), m_gpu.photos.Photo(static_cast<int>(i)));
    }
    m_photoLook = ReadPhotoLook(m_config);
    m_photoQueue.Reset(static_cast<int>(spots.size()));
    m_photoKeys.clear();
}

int TownSession::ShownPhoto() const
{
    const photo::Spot* shown = m_scene.Camera().Shown();
    const std::vector<photo::Spot>& spots = m_scene.Spots().All();
    for (std::size_t i = 0; shown != nullptr && i < spots.size(); ++i)
    {
        if (spots[i].id == shown->id)
        {
            return static_cast<int>(i);
        }
    }
    return -1;
}

void TownSession::DrawPhotos()
{
    if (!m_gpu.photos.Ready() || m_gpu.models.Switching())
    {
        return; // a switch draws two pictures already
    }
    const std::vector<photo::Spot>& spots = m_scene.Spots().All();
    // WHY only in the night: in a photo a thing may be half way to its new place, and no photo is looked at there
    if (m_photoKeys.empty() || m_scene.Moment() == day::Moment::Night)
    {
        m_photoKeys.clear();
        for (const photo::Spot& spot : spots)
        {
            m_photoKeys.push_back(photo::StateKey(m_scene.Progress().Seen(spot.moment)));
        }
        m_photoQueue.Update(m_photoKeys);
    }
    const int next = m_photoQueue.Next(ShownPhoto());
    if (next < 0)
    {
        return;
    }
    const std::size_t i = static_cast<std::size_t>(next);
    const bool goesOn = m_photoPosed == std::pair{next, m_photoKeys[i]};
    m_photoPosed = {next, m_photoKeys[i]};
    if (spots[i].placed && !DrawPhoto(next, spots[i], goesOn))
    {
        return; // its turn again in the next frame
    }
    m_photoPosed = {-1, 0};
    m_photoQueue.Drawn(next, m_photoKeys[i]);
    if (m_photoQueue.WaitingCount() == 0)
    {
        DL_LOG_INFO("Photo", "the photos show the world as it is (%s was the last drawn)", spots[i].id.c_str());
    }
}

bool TownSession::DrawPhoto(int index, const photo::Spot& spot, bool goesOn)
{
    const scene::Scenery scenery = scene::SceneryOf(spot.moment);
    Vec3 eye = spot.stand; // her eye there: over the floor a body stands on, a step can be higher than the number in the table
    m_moments.FloorAt(spot.stand.x, spot.stand.z, spot.stand.y + 0.6f, spot.stand.y - 0.6f, scenery.state, eye.y);
    eye.y += m_player.GetSettings().eyeHeight;
    std::vector<cast::Placed> people;
    AddStanding(spot.moment, spot.stand, people);
    if (!m_gpu.cast.PlaceInPhoto(m_gpu.models, people, eye, goesOn))
    {
        return false;
    }
    std::vector<scene::SceneObject> table(kDrawCapacity);
    int count = town::AddSea(eye, table.data(), 0, kDrawCapacity, m_town.sea);
    count = m_things.AddDraw(table.data(), count, kDrawCapacity, &eye, scene::StateBit(scenery.state));
    count = AddLines(table.data(), count, nullptr);
    count = AddPlaceholders(people, table.data(), count);
    if (const LightingSettings& light = m_gpu.models.Lighting(); light.halos)
    {
        const float from[3] = {eye.x, eye.y, eye.z};
        count = town::AddHalos(m_townLamps, from, light.haloCore, m_gpu.models.Time(), table.data(), count, kDrawCapacity);
    }

    using namespace DirectX;
    const XMMATRIX view = XMMatrixLookToLH(XMVectorSet(eye.x, eye.y, eye.z, 1.0f),
                                           XMVectorSet(std::cos(spot.pitch) * std::sin(spot.yaw), std::sin(spot.pitch),
                                                       std::cos(spot.pitch) * std::cos(spot.yaw), 0.0f),
                                           XMVectorSet(0.0f, 1.0f, 0.0f, 0.0f));
    // the finder's square is kFinderShare of the screen's height, and so is the tangent of half its angle
    const float half = std::atan(kFinderShare * std::tan(0.5f * XMConvertToRadians(photo::kFinderFovDeg)));
    ID3D11DeviceContext* context = m_gpu.device->GetContext();
    const StateGuard guard(context);
    ID3D11ShaderResourceView* picture =
        m_gpu.models.DrawPhoto(context, view, MakeProjection(1.0f, XMConvertToDegrees(2.0f * half)), XMFLOAT3(eye.x, eye.y, eye.z),
                               scenery, table.data(), count, PhotoTargets::kSize);
    m_gpu.photos.Grade(context, index, picture,
                       MakePhotoConstants(m_gpu.models.Lighting(), m_gpu.models.LightingOf(scenery), m_photoLook));
    return true;
}

} // namespace dl
