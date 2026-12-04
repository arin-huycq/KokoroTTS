# KokoroTTS — Cài đặt và mở bằng nhấp đúp (Windows)

## Bắt đầu

1. Giải nén toàn bộ thư mục `KokoroTTS` ra máy. Không chạy bên trong ZIP.
2. Nhấp đúp `setup.bat`, chờ đến dòng **SETUP OK**. Lần đầu cần Internet để tải thư viện và model; có thể mất nhiều phút. Không mở nhiều setup cùng lúc.
3. Nhấp đúp `run.bat` để mở giao diện V3. `Run_V3.bat` cũng mở cùng giao diện.
4. Chọn bài mẫu, bấm Generate. Kết quả nằm trong `output`.

Nếu quên bước 2, `run.bat` sẽ gọi setup khi thiếu dấu xác nhận cài đặt hoặc model.
Không cần kích hoạt môi trường bằng terminal. Không cần cài Git nếu tải ZIP source.

## Nếu máy chưa có Python

Setup báo rõ nếu không tìm thấy Python phù hợp; không tự cài phần mềm hệ thống.
Cài Python **3.12 64-bit** từ https://www.python.org/downloads/windows/ (Windows installer 64-bit).
Trong bộ cài, bật Python Launcher, Tcl/Tk và `Add python.exe to PATH`.
Đóng cửa sổ setup cũ rồi nhấp đúp `setup.bat` lại.
Setup yêu cầu Python 3.12 64-bit; snapshot lấy từ môi trường Python 3.12.10 đã chạy Kokoro.
Nếu `.venv` cũ bị hỏng hoặc không tương thích, đóng ứng dụng, đổi tên nó thành `.venv_backup` rồi chạy setup lại.

## Setup làm gì?

- Tạo `.venv` nếu chưa có, cài theo `requirements_V3.lock.txt` (17 phiên bản lấy từ môi trường đã hoạt động).
- Kiểm tra Tkinter, dependency, FFmpeg; tải hai tài nguyên từ release của dự án kokoro-onnx:
  - https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.onnx
  - https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin
- Bỏ qua file tài nguyên đã có và khác rỗng; bước cuối kiểm tra khả năng nạp và tạo audio.
- Tải vào `.part`, chỉ đổi tên khi hoàn tất; nếu lỗi thử tối đa 3 lần, tải lại từ đầu.
- Thử tạo `output/setup_test.wav`, kiểm tra bài mẫu; chỉ đánh dấu thành công sau khi mọi bước qua.
- Ghi log vào `logs/setup.log` (mỗi lần setup ghi lại log).

Tài nguyên được kiểm tra độ dài tải và khả năng sử dụng, chưa có kiểm tra checksum cố định.
Setup giữ nguyên cấu hình, bài học và file model đang có. Nếu model cũ lỗi, đổi tên file đó thành `.backup` rồi chạy lại.
Lock file cố định phiên bản package, không khóa hash wheel hoặc Python patch; chưa xác nhận cài mới trên Windows.

## Dùng hằng ngày

Mở `run.bat`. Kokoro xử lý tại máy sau khi đã chuẩn bị đủ dữ liệu; Edge TTS cần Internet.
Edge TTS là tùy chọn ngoài lock CPU, không được setup cài hoặc kiểm tra mặc định. Nếu cần, xem README_V3.md; Edge chưa được kiểm thử và phiên bản chưa được khóa.
Bài học JSON đặt vào `lessons`, bấm Refresh lessons. Hướng dẫn giao diện chi tiết ở `README_V3.md`.
Nếu ứng dụng lỗi sau khi đổi thư viện hoặc cập nhật source, chạy `setup.bat` lại.

## Chép vào dự án đang có

Sao chép các file trong thư mục này vào thư mục chứa `Gym_Listening_V3.py`.
Đồng ý thay thế `Run_V3.bat` và `.gitignore` nếu bạn chưa tự chỉnh hai file đó; nếu đã chỉnh, so sánh/gộp trước.
Giữ `.venv`, model, `config.json` và bài học riêng hiện có. ZIP này không kèm `config.json` riêng của máy gửi.
Code ứng dụng và các bài học được giữ nguyên từ bản gửi; chỉ bổ sung bộ setup, launcher và hướng dẫn.

## Đưa lên GitHub

`.gitignore` bỏ môi trường, model, output, cache, config cá nhân, log; giữ hai bài SAMPLE.
Các bài cá nhân ngoài hai SAMPLE bị ignore khi thêm mới vào Git.
File đã được commit trước đó không tự bị bỏ khỏi lịch sử chỉ vì thêm `.gitignore`.
Với lần push đã lỗi vì dung lượng, cần xử lý commit cũ riêng trước khi push lại; setup không sửa lịch sử Git.

## Khi gặp lỗi

Giữ cửa sổ lỗi hoặc gửi `logs/setup.log`. Nếu chưa tới bước chạy Python thì chỉ có thông báo trong cửa sổ.
Mạng bị gián đoạn: kiểm tra Internet rồi chạy setup lại. File đã tải xong được giữ lại.
Không cần chạy bằng Administrator trong thư mục người dùng có quyền ghi.

## Phạm vi kiểm thử bản bàn giao

Đã kiểm tra cú pháp Python, các bài học dry-run và logic tải file (thành công, bỏ qua file cũ, lỗi tải thiếu).
Chưa chạy end-to-end trên Windows, chưa xác nhận cài thư viện và inference thật trên máy của bạn.
Script sẽ thực hiện các kiểm tra thực tế đó trên PC và chỉ báo SETUP OK nếu vượt qua.
