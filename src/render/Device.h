// Device.h - DXGI adapter choice, D3D11 device + immediate context, flip-model swap chain, back-buffer view.
// Owns:      factory, device, context, swap chain, back-buffer RTV, debug interfaces.
// Colour:    the swap chain is R8G8B8A8_UNORM; the frame is drawn through an R8G8B8A8_UNORM_SRGB view, so shaders output LINEAR
//            colour and the hardware writes sRGB (see docs/CONVENTIONS.md).
// Adapters:  listed in "high performance first" order (IDXGIFactory6). On a laptop with two GPUs the first hardware
//            adapter is the discrete one. Choose another with --adapter N or [render] adapter = N.
// Depth:     none here: the screen only receives the graded picture and the overlay. The picture's depth, multisampled
//            like it, belongs to Models (Models::MakePicture; docs/CONVENTIONS.md, "Depth").
// Threading: main thread only (it is also the render thread).
#pragma once

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

#include <d3d11_1.h>
#include <dxgi1_6.h>
#include <wrl/client.h>

#include <string>
#include <vector>

namespace dl
{

struct Image;
class Device
{
  public:
    Device() = default;
    ~Device();
    Device(const Device&) = delete;
    Device& operator=(const Device&) = delete;

    /// requestedAdapter: -1 = the first hardware adapter, otherwise the index printed in the log.
    bool Init(HWND hwnd, int width, int height, int requestedAdapter, bool vsync);
    void Shutdown();

    /// Call when the client size changed. Ignores 0 x 0 (minimised).
    bool Resize(int width, int height);

    /// Binds the back buffer, sets the viewport and clears it. `linearClear` is linear RGBA.
    void BeginFrame(const float linearClear[4]);
    /// Presents. Detects a removed device: logs the reason and sets Lost(); TownSession then builds new GPU objects
    /// (Gpu::Recover).
    void EndFrame();
    /// Copies the back buffer as it is now (before EndFrame: a flip-model swap chain drops it at Present) into `out`,
    /// 8-bit RGBA with the sRGB bytes the screen shows. For --shot (app/TownSession.h); it stalls the GPU, so never
    /// in a normal frame.
    bool ReadBackBuffer(Image& out);

    void SetVsync(bool vsync)
    {
        m_vsync = vsync;
    }
    bool Lost() const
    {
        return m_lost;
    }

    ID3D11Device* GetDevice() const
    {
        return m_device.Get();
    }
    ID3D11DeviceContext* GetContext() const
    {
        return m_context.Get();
    }
    ID3DUserDefinedAnnotation* GetAnnotation() const
    {
        return m_annotation.Get();
    }
    const std::wstring& AdapterName() const
    {
        return m_adapterName;
    }
    int Width() const
    {
        return m_width;
    }
    int Height() const
    {
        return m_height;
    }

  private:
    bool CreateBackBufferView();
    /// After the first Present of the device: returns when the driver and the GPU are through it (Device.cpp says why).
    void WaitForFirstPresent();
    /// Writes what the debug layer has said since the last call into the log, each kind of message once.
    void LogDebugMessages();
    /// How much video memory this program holds and how much Windows leaves it, for the note of a lost device.
    void LogMemory() const;

    Microsoft::WRL::ComPtr<IDXGIFactory2> m_factory;
    Microsoft::WRL::ComPtr<IDXGIAdapter3> m_adapter; ///< asked for the memory in use
    Microsoft::WRL::ComPtr<ID3D11Device> m_device;
    Microsoft::WRL::ComPtr<ID3D11DeviceContext> m_context;
    Microsoft::WRL::ComPtr<ID3DUserDefinedAnnotation> m_annotation;
    Microsoft::WRL::ComPtr<IDXGISwapChain1> m_swapChain;
    Microsoft::WRL::ComPtr<ID3D11RenderTargetView> m_backBufferRtv;
    Microsoft::WRL::ComPtr<ID3D11Debug> m_debug; // only when the debug layer is on
    Microsoft::WRL::ComPtr<ID3D11InfoQueue> m_messages; // likewise
    std::vector<D3D11_MESSAGE_ID> m_logged;             ///< the kinds of message that are in the log already

    std::wstring m_adapterName;
    int m_width = 0;
    int m_height = 0;
    bool m_vsync = true;
    bool m_lost = false;
    bool m_presented = false; ///< the first Present is done and waited for
};
} // namespace dl
