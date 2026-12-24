// ModelsPhoto.cpp - the scene drawn once more for a photo (docs/DESIGN.md 12.1; the photos: render/PhotoTargets.h).
// Why the passes of the frame, and no simpler ones: a photo lines up with the world in the viewfinder, so it has to be the same
//          picture: the same light, water and plants. DrawObjects takes any target; what differs is swapped here for the
//          length of the call.
// Swapped: the copies for the water (of the photo's size: drawn through the frame's, both would be made again twice a frame), the
//          objects, and the timer (off: its parts are those of the frame).
#include "render/ModelsInternal.h"

#include "render/StateGuard.h"

#include <utility>

using namespace DirectX;

namespace dl
{

ID3D11ShaderResourceView* Models::DrawPhoto(ID3D11DeviceContext* context, const XMMATRIX& view, const XMMATRIX& projection,
                                            const XMFLOAT3& eye, const scene::Scenery& scenery, const scene::SceneObject* objects,
                                            int count, UINT size)
{
    if (context == nullptr || !m_shaders.sceneVS || !m_shaders.scenePS || size == 0)
    {
        return nullptr;
    }
    if (size != m_photoSize)
    {
        LayerTarget fresh;
        const HRESULT hr = MakePicture(size, size, fresh);
        if (FAILED(hr))
        {
            DL_LOG_ERROR("Models", "the picture of a photo (%u x %u) could not be made (0x%08X)", size, size, static_cast<unsigned>(hr));
            return nullptr;
        }
        SetDebugName(fresh.color.Get(), "Models.Photo.Color");
        SetDebugName(fresh.depth.Get(), "Models.Photo.Depth");
        m_photoPicture = std::move(fresh);
        m_photoSize = size;
    }
    const StateGuard guard(context);
    const float* horizon = LightingOf(scenery).horizon;
    const float clear[4] = {horizon[0], horizon[1], horizon[2], 0.0f}; // linear, before the grade
    context->ClearRenderTargetView(m_photoPicture.renderView.Get(), clear);
    context->ClearDepthStencilView(m_photoPicture.depthView.Get(), D3D11_CLEAR_DEPTH, 1.0f, 0);
    ID3D11RenderTargetView* target = m_photoPicture.renderView.Get();
    context->OMSetRenderTargets(1, &target, m_photoPicture.depthView.Get());
    const D3D11_VIEWPORT viewport{0.0f, 0.0f, static_cast<float>(size), static_cast<float>(size), 0.0f, 1.0f};
    context->RSSetViewports(1, &viewport);

    std::swap(m_reflect, m_photoReflect);
    const scene::SceneObject* shown = std::exchange(m_objects, objects);
    const int shownCount = std::exchange(m_objectCount, count);
    GpuTimer* timer = std::exchange(m_timer, nullptr);
    m_inPhoto = true;
    BindScenePipeline(context);
    DrawObjects(context, view, projection, eye, scenery, 0, m_photoPicture);
    m_inPhoto = false;
    m_timer = timer;
    m_objectCount = shownCount;
    m_objects = shown;
    std::swap(m_reflect, m_photoReflect);

    ResolveColour(context, m_photoPicture, m_photoPicture.resolvedView.Get()); // the grade reads it at one sample
    return m_photoPicture.shaderView.Get();
}

} // namespace dl
