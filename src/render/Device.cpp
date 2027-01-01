#include "render/Device.h"

#include "core/Log.h"
#include "render/GpuDebug.h"
#include "render/Image.h"

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <vector>

using Microsoft::WRL::ComPtr;

namespace dl
{
namespace
{
std::string ToUtf8(const wchar_t* wide)
{
    const int size = WideCharToMultiByte(CP_UTF8, 0, wide, -1, nullptr, 0, nullptr, nullptr);
    if (size <= 1)
    {
        return std::string();
    }
    std::string out(static_cast<std::size_t>(size - 1), '\0');
    WideCharToMultiByte(CP_UTF8, 0, wide, -1, out.data(), size, nullptr, nullptr);
    return out;
}

/// All adapters, best performance first when the OS supports IDXGIFactory6.
std::vector<ComPtr<IDXGIAdapter1>> EnumerateAdapters(IDXGIFactory2* factory)
{
    std::vector<ComPtr<IDXGIAdapter1>> adapters;
    ComPtr<IDXGIFactory6> factory6;
    if (SUCCEEDED(factory->QueryInterface(IID_PPV_ARGS(&factory6))))
    {
        for (UINT i = 0;; ++i)
        {
            ComPtr<IDXGIAdapter1> adapter;
            if (FAILED(factory6->EnumAdapterByGpuPreference(i, DXGI_GPU_PREFERENCE_HIGH_PERFORMANCE, IID_PPV_ARGS(&adapter))))
            {
                break; // DXGI_ERROR_NOT_FOUND after the last one
            }
            adapters.push_back(adapter);
        }
    }
    else
    {
        DL_LOG_WARN("Device", "IDXGIFactory6 is not available: adapters are listed in the driver's order");
        for (UINT i = 0;; ++i)
        {
            ComPtr<IDXGIAdapter1> adapter;
            if (FAILED(factory->EnumAdapters1(i, &adapter)))
            {
                break;
            }
            adapters.push_back(adapter);
        }
    }
    return adapters;
}
} // namespace

Device::~Device()
{
    Shutdown();
}

bool Device::Init(HWND hwnd, int width, int height, int requestedAdapter, bool vsync)
{
    m_vsync = vsync;
    m_width = width;
    m_height = height;

    // ---- factory (with the DXGI debug layer in Debug builds; it needs the "Graphics Tools" optional feature)
    UINT factoryFlags = 0;
#if defined(_DEBUG)
    factoryFlags |= DXGI_CREATE_FACTORY_DEBUG;
#endif
    HRESULT hr = CreateDXGIFactory2(factoryFlags, IID_PPV_ARGS(&m_factory));
    if (FAILED(hr) && factoryFlags != 0)
    {
        DL_LOG_WARN("Device", "DXGI debug factory failed (0x%08X): continuing without it", static_cast<unsigned>(hr));
        hr = CreateDXGIFactory2(0, IID_PPV_ARGS(&m_factory));
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Device", "CreateDXGIFactory2 failed (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }

    // ---- adapters: log all of them, then choose
    const auto adapters = EnumerateAdapters(m_factory.Get());
    int firstHardware = -1;
    for (std::size_t i = 0; i < adapters.size(); ++i)
    {
        DXGI_ADAPTER_DESC1 desc{};
        adapters[i]->GetDesc1(&desc);
        const bool software = (desc.Flags & DXGI_ADAPTER_FLAG_SOFTWARE) != 0;
        if (!software && firstHardware < 0)
        {
            firstHardware = static_cast<int>(i);
        }
        DL_LOG_INFO("Device", "adapter [%zu] %s  vram %zu MB  vendor 0x%04X%s", i, ToUtf8(desc.Description).c_str(),
                    static_cast<std::size_t>(desc.DedicatedVideoMemory / (1024 * 1024)), desc.VendorId,
                    software ? "  (software)" : "");
    }
    int chosen = firstHardware;
    if (requestedAdapter >= 0)
    {
        if (static_cast<std::size_t>(requestedAdapter) < adapters.size())
        {
            chosen = requestedAdapter;
        }
        else
        {
            DL_LOG_WARN("Device", "adapter %d does not exist: using the first hardware adapter instead",
                        requestedAdapter);
        }
    }
    if (chosen < 0)
    {
        DL_LOG_ERROR("Device", "no hardware adapter found");
        return false;
    }
    {
        DXGI_ADAPTER_DESC1 desc{};
        adapters[static_cast<std::size_t>(chosen)]->GetDesc1(&desc);
        m_adapterName = desc.Description;
        DL_LOG_INFO("Device", "using adapter [%d] %s", chosen, ToUtf8(desc.Description).c_str());
    }

    // ---- device (feature level 11_0 is the minimum of the project)
    const D3D_FEATURE_LEVEL levels[] = {D3D_FEATURE_LEVEL_11_1, D3D_FEATURE_LEVEL_11_0};
    UINT flags = 0;
#if defined(_DEBUG)
    flags |= D3D11_CREATE_DEVICE_DEBUG;
#endif
    D3D_FEATURE_LEVEL obtained{};
    IDXGIAdapter1* adapter = adapters[static_cast<std::size_t>(chosen)].Get();
    hr = D3D11CreateDevice(adapter, D3D_DRIVER_TYPE_UNKNOWN, nullptr, flags, levels, ARRAYSIZE(levels),
                           D3D11_SDK_VERSION, &m_device, &obtained, &m_context);
    if (FAILED(hr) && (flags & D3D11_CREATE_DEVICE_DEBUG) != 0)
    {
        DL_LOG_WARN("Device",
                    "D3D11 debug layer is not available (0x%08X). Install: Settings > System > Optional features > "
                    "Graphics Tools",
                    static_cast<unsigned>(hr));
        flags &= ~static_cast<UINT>(D3D11_CREATE_DEVICE_DEBUG);
        hr = D3D11CreateDevice(adapter, D3D_DRIVER_TYPE_UNKNOWN, nullptr, flags, levels, ARRAYSIZE(levels),
                               D3D11_SDK_VERSION, &m_device, &obtained, &m_context);
    }
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Device", "D3D11CreateDevice failed (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }
    DL_LOG_INFO("Device", "feature level %s, debug layer %s", obtained == D3D_FEATURE_LEVEL_11_1 ? "11_1" : "11_0",
                (flags & D3D11_CREATE_DEVICE_DEBUG) != 0 ? "ON" : "off");
    SetDebugName(m_device.Get(), "Device");
    adapters[static_cast<std::size_t>(chosen)].As(&m_adapter); // null before Windows 10: no memory is said then

    if ((flags & D3D11_CREATE_DEVICE_DEBUG) != 0)
    {
        m_device.As(&m_debug);
        m_device.As(&m_messages);
        // WHY only with a debugger attached: a break-on-error without a debugger would kill the program.
        if (IsDebuggerPresent() != 0 && m_messages != nullptr)
        {
            m_messages->SetBreakOnSeverity(D3D11_MESSAGE_SEVERITY_CORRUPTION, TRUE);
            m_messages->SetBreakOnSeverity(D3D11_MESSAGE_SEVERITY_ERROR, TRUE);
        }
    }
    m_context.As(&m_annotation); // may stay null on very old runtimes: GpuEvent handles that

    // ---- swap chain (flip model: the modern presentation path)
    DXGI_SWAP_CHAIN_DESC1 sd{};
    sd.Width = static_cast<UINT>(width);
    sd.Height = static_cast<UINT>(height);
    sd.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
    sd.SampleDesc.Count = 1;
    sd.BufferUsage = DXGI_USAGE_RENDER_TARGET_OUTPUT;
    sd.BufferCount = 2;
    sd.SwapEffect = DXGI_SWAP_EFFECT_FLIP_DISCARD;
    hr = m_factory->CreateSwapChainForHwnd(m_device.Get(), hwnd, &sd, nullptr, nullptr, &m_swapChain);
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Device", "CreateSwapChainForHwnd failed (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }
    m_factory->MakeWindowAssociation(hwnd, DXGI_MWA_NO_ALT_ENTER); // fullscreen switching comes later, deliberately
    return CreateBackBufferView();
}

bool Device::CreateBackBufferView()
{
    ComPtr<ID3D11Texture2D> backBuffer;
    HRESULT hr = m_swapChain->GetBuffer(0, IID_PPV_ARGS(&backBuffer));
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Device", "GetBuffer failed (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }
    // WHY an sRGB view on a UNORM buffer: flip-model swap chains must be UNORM, but the view may be sRGB.
    D3D11_RENDER_TARGET_VIEW_DESC rtv{};
    rtv.Format = DXGI_FORMAT_R8G8B8A8_UNORM_SRGB;
    rtv.ViewDimension = D3D11_RTV_DIMENSION_TEXTURE2D;
    hr = m_device->CreateRenderTargetView(backBuffer.Get(), &rtv, &m_backBufferRtv);
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Device", "CreateRenderTargetView failed (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }
    SetDebugName(backBuffer.Get(), "Frame.BackBuffer");
    SetDebugName(m_backBufferRtv.Get(), "Frame.BackBufferRTV");
    return true;
}

bool Device::Resize(int width, int height)
{
    if (width <= 0 || height <= 0 || m_swapChain == nullptr)
    {
        return true;
    }
    m_context->OMSetRenderTargets(0, nullptr, nullptr);
    m_backBufferRtv.Reset(); // all views of the back buffer must be gone before ResizeBuffers
    const HRESULT hr =
        m_swapChain->ResizeBuffers(0, static_cast<UINT>(width), static_cast<UINT>(height), DXGI_FORMAT_UNKNOWN, 0);
    if (FAILED(hr))
    {
        DL_LOG_ERROR("Device", "ResizeBuffers failed (0x%08X)", static_cast<unsigned>(hr));
        return false;
    }
    m_width = width;
    m_height = height;
    DL_LOG_INFO("Device", "resized to %d x %d", width, height);
    return CreateBackBufferView();
}

void Device::BeginFrame(const float linearClear[4])
{
    ID3D11RenderTargetView* rtv = m_backBufferRtv.Get();
    m_context->OMSetRenderTargets(1, &rtv, nullptr);
    D3D11_VIEWPORT vp{0.0f, 0.0f, static_cast<float>(m_width), static_cast<float>(m_height), 0.0f, 1.0f};
    m_context->RSSetViewports(1, &vp);
    m_context->ClearRenderTargetView(rtv, linearClear);
}

bool Device::ReadBackBuffer(Image& out)
{
    ComPtr<ID3D11Texture2D> backBuffer;
    if (m_swapChain == nullptr || FAILED(m_swapChain->GetBuffer(0, IID_PPV_ARGS(&backBuffer))))
    {
        return false;
    }
    // the GPU cannot be read directly: a STAGING copy can, once the copy is done (Map waits for it)
    D3D11_TEXTURE2D_DESC desc{};
    backBuffer->GetDesc(&desc);
    desc.Usage = D3D11_USAGE_STAGING;
    desc.BindFlags = 0;
    desc.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
    desc.MiscFlags = 0;
    ComPtr<ID3D11Texture2D> staging;
    if (desc.Format != DXGI_FORMAT_R8G8B8A8_UNORM || FAILED(m_device->CreateTexture2D(&desc, nullptr, &staging)))
    {
        return false;
    }
    m_context->CopyResource(staging.Get(), backBuffer.Get());
    D3D11_MAPPED_SUBRESOURCE mapped{};
    if (FAILED(m_context->Map(staging.Get(), 0, D3D11_MAP_READ, 0, &mapped)))
    {
        return false;
    }
    out.width = desc.Width;
    out.height = desc.Height;
    out.rgba.resize(static_cast<std::size_t>(desc.Width) * desc.Height * 4u);
    for (UINT y = 0; y < desc.Height; ++y) // a row of the mapped texture may be longer than width * 4 (RowPitch)
    {
        std::memcpy(&out.rgba[static_cast<std::size_t>(y) * desc.Width * 4u],
                    static_cast<const std::uint8_t*>(mapped.pData) + static_cast<std::size_t>(y) * mapped.RowPitch,
                    static_cast<std::size_t>(desc.Width) * 4u);
    }
    m_context->Unmap(staging.Get(), 0);
    return true;
}

void Device::EndFrame()
{
    const HRESULT hr = m_swapChain->Present(m_vsync ? 1 : 0, 0);
    LogDebugMessages();
    if (hr == DXGI_ERROR_DEVICE_REMOVED || hr == DXGI_ERROR_DEVICE_RESET)
    {
        DL_LOG_ERROR("Device", "device lost (Present 0x%08X, reason 0x%08X)", static_cast<unsigned>(hr),
                     static_cast<unsigned>(m_device->GetDeviceRemovedReason()));
        LogMemory();
        m_lost = true; // TownSession sees Lost() and makes a new Device (Gpu::Recover); this object is not used again
    }
    else if (!m_presented)
    {
        m_presented = true;
        WaitForFirstPresent();
    }
}

void Device::LogMemory() const
{
    DXGI_QUERY_VIDEO_MEMORY_INFO memory{};
    if (m_adapter == nullptr || FAILED(m_adapter->QueryVideoMemoryInfo(0, DXGI_MEMORY_SEGMENT_GROUP_LOCAL, &memory)))
    {
        return;
    }
    // over the budget Windows moves pictures in and out of the video memory, and a frame waits for them
    DL_LOG_INFO("Device", "video memory: %llu MB in use, %llu MB the budget of this program", memory.CurrentUsage >> 20, memory.Budget >> 20);
}

// WHY: the layer writes to a debugger's window only; without this the log of a Debug run says "0 errors" whatever the layer
// found, and tools/check.py counts the errors of the log. Once for each kind: a wrong call comes back in every frame.
void Device::LogDebugMessages()
{
    if (m_messages == nullptr)
    {
        return;
    }
    const UINT64 count = m_messages->GetNumStoredMessages();
    for (UINT64 i = 0; i < count; ++i)
    {
        SIZE_T size = 0;
        if (FAILED(m_messages->GetMessage(i, nullptr, &size)) || size < sizeof(D3D11_MESSAGE))
        {
            continue;
        }
        std::vector<std::max_align_t> buffer(size / sizeof(std::max_align_t) + 1); // the text follows the struct in the same block
        auto* message = reinterpret_cast<D3D11_MESSAGE*>(buffer.data());
        if (FAILED(m_messages->GetMessage(i, message, &size)) || message->Severity > D3D11_MESSAGE_SEVERITY_WARNING ||
            std::find(m_logged.begin(), m_logged.end(), message->ID) != m_logged.end())
        {
            continue;
        }
        m_logged.push_back(message->ID);
        if (message->Severity == D3D11_MESSAGE_SEVERITY_WARNING)
        {
            DL_LOG_WARN("D3D11", "%s", message->pDescription);
        }
        else
        {
            DL_LOG_ERROR("D3D11", "%s", message->pDescription);
        }
    }
    m_messages->ClearStoredMessages();
}

// WHY: with the first Present of a device the NVIDIA driver (seen with 32.0.16.2124) starts an object that follows the
// foreground window, on a thread of its own, and lets the pointer to it be seen before the object is whole. A second
// Present inside that moment reads a lock that is still null and the driver crashes (nvwgf2umx.dll+0x3883eb, +0x3884db
// or +0x3888d5: three readers of that pointer). The first frames of a run are not held back by the screen, so the
// second Present comes under a millisecond after the first. An event query is answered when everything before it is
// done; past it the object was whole on each of 6000 devices tried, without it on 7 of 10. Once for each device; no
// later frame waits. (Rejected: D3D11_CREATE_DEVICE_PREVENT_INTERNAL_THREADING_OPTIMIZATIONS closes the gap too, but
// takes the driver's threads from every frame; a Sleep only guesses the time.)
void Device::WaitForFirstPresent()
{
    D3D11_QUERY_DESC desc{};
    desc.Query = D3D11_QUERY_EVENT;
    ComPtr<ID3D11Query> done;
    if (FAILED(m_device->CreateQuery(&desc, &done)))
    {
        DL_LOG_WARN("Device", "the event query could not be made: the first Present is not waited for");
        return;
    }
    const ULONGLONG start = GetTickCount64();
    m_context->End(done.Get()); // an event query has only an End
    // S_FALSE is "not yet"; a lost device answers with an error, so the loop always ends. The first GetData flushes.
    while (m_context->GetData(done.Get(), nullptr, 0, 0) == S_FALSE)
    {
        Sleep(0);
    }
    DL_LOG_INFO("Device", "first Present done after %llu ms", GetTickCount64() - start);
}

void Device::Shutdown()
{
    if (m_context != nullptr)
    {
        m_context->ClearState();
        m_context->Flush();
    }
    LogDebugMessages(); // what the last frame and the clean-up said
    m_messages.Reset();
    m_backBufferRtv.Reset();
    m_swapChain.Reset();
    m_annotation.Reset();
    m_context.Reset();
    if (m_debug != nullptr)
    {
        // Everything else is released: whatever is listed now (other than the device itself) is a leak.
        m_debug->ReportLiveDeviceObjects(D3D11_RLDO_DETAIL | D3D11_RLDO_IGNORE_INTERNAL);
        m_debug.Reset();
    }
    m_device.Reset();
    m_factory.Reset();
}
} // namespace dl
