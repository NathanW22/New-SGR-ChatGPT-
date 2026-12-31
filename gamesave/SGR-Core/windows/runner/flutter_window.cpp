#include "flutter_window.h"

#include <optional>
#include <commdlg.h>
#include <flutter/standard_method_codec.h>

#include "flutter/generated_plugin_registrant.h"

FlutterWindow::FlutterWindow(const flutter::DartProject& project)
    : project_(project) {}

FlutterWindow::~FlutterWindow() {}

bool FlutterWindow::OnCreate() {
  if (!Win32Window::OnCreate()) {
    return false;
  }

  RECT frame = GetClientArea();

  // The size here must match the window dimensions to avoid unnecessary surface
  // creation / destruction in the startup path.
  flutter_controller_ = std::make_unique<flutter::FlutterViewController>(
      frame.right - frame.left, frame.bottom - frame.top, project_);
  // Ensure that basic setup of the controller was successful.
  if (!flutter_controller_->engine() || !flutter_controller_->view()) {
    return false;
  }
  RegisterPlugins(flutter_controller_->engine());
  // SGR device-exchange-1240. The app verifies a local copy before publishing.
  exchange_channel_ = std::make_unique<flutter::MethodChannel<flutter::EncodableValue>>(
      flutter_controller_->engine()->messenger(), "sgr/device_exchange",
      &flutter::StandardMethodCodec::GetInstance());
  exchange_channel_->SetMethodCallHandler(
      [this](const auto& call, auto reply) {
        const bool save = call.method_name() == "save";
        if (!save && call.method_name() != "open") {
          reply->NotImplemented();
          return;
        }
        const auto* raw = std::get_if<std::string>(call.arguments());
        if (!raw || raw->empty()) {
          reply->Error("path", "Missing staging path.");
          return;
        }
        const int length = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS,
                                                raw->c_str(), -1, nullptr, 0);
        if (!length) {
          reply->Error("path", "Invalid staging path.");
          return;
        }
        std::wstring staging(length, L'\0');
        MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, raw->c_str(), -1,
                            staging.data(), length);
        wchar_t selected[32768] = {};
        OPENFILENAMEW dialog = {};
        dialog.lStructSize = sizeof(dialog);
        dialog.hwndOwner = GetHandle();
        dialog.lpstrFilter = L"SGR campaign (*.sgrsave)\0*.sgrsave\0\0";
        dialog.lpstrFile = selected;
        dialog.nMaxFile = 32768;
        dialog.lpstrDefExt = L"sgrsave";
        dialog.Flags = OFN_NOCHANGEDIR | OFN_PATHMUSTEXIST | OFN_EXPLORER |
                       OFN_HIDEREADONLY | (save ? 0 : OFN_FILEMUSTEXIST);
        if (!(save ? GetSaveFileNameW(&dialog) : GetOpenFileNameW(&dialog))) {
          if (CommDlgExtendedError()) {
            reply->Error("picker", "Document picker failed.");
          } else {
            reply->Success(flutter::EncodableValue(false));
          }
          return;
        }
        const auto* source = save ? staging.c_str() : selected;
        const auto* target = save ? selected : staging.c_str();
        WIN32_FILE_ATTRIBUTE_DATA info = {};
        if (!GetFileAttributesExW(source, GetFileExInfoStandard, &info) ||
            (info.dwFileAttributes & (FILE_ATTRIBUTE_REPARSE_POINT | FILE_ATTRIBUTE_DIRECTORY)) ||
            info.nFileSizeHigh || info.nFileSizeLow > 96u * 1024u * 1024u ||
            !CopyFileW(source, target, TRUE)) {
          reply->Error("copy", "Choose a readable save and a new file name.");
          return;
        }
        reply->Success(flutter::EncodableValue(true));
      });

  SetChildContent(flutter_controller_->view()->GetNativeWindow());

  flutter_controller_->engine()->SetNextFrameCallback([&]() {
    this->Show();
  });

  // Flutter can complete the first frame before the "show window" callback is
  // registered. The following call ensures a frame is pending to ensure the
  // window is shown. It is a no-op if the first frame hasn't completed yet.
  flutter_controller_->ForceRedraw();

  return true;
}

void FlutterWindow::OnDestroy() {
  exchange_channel_.reset();
  if (flutter_controller_) {
    flutter_controller_ = nullptr;
  }

  Win32Window::OnDestroy();
}

LRESULT
FlutterWindow::MessageHandler(HWND hwnd, UINT const message,
                              WPARAM const wparam,
                              LPARAM const lparam) noexcept {
  // Give Flutter, including plugins, an opportunity to handle window messages.
  if (flutter_controller_) {
    std::optional<LRESULT> result =
        flutter_controller_->HandleTopLevelWindowProc(hwnd, message, wparam,
                                                      lparam);
    if (result) {
      return *result;
    }
  }

  switch (message) {
    case WM_FONTCHANGE:
      flutter_controller_->engine()->ReloadSystemFonts();
      break;
  }

  return Win32Window::MessageHandler(hwnd, message, wparam, lparam);
}
