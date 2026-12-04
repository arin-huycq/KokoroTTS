> Cài máy mới: xem README.md và nhấp đúp setup.bat trước. Phần cài đặt cũ bên dưới dành cho máy đã chuẩn bị môi trường. Bản source này có W01-D02_SAMPLE.json; không kèm W01-D02_TECH_TEST.json được nhắc trong hướng dẫn cũ.

# Gym Listening Generator V3 — local preview release

## Cài đặt một lần (Windows)

Giải nén **các file bên trong ZIP** trực tiếp vào `C:\Learn\English\KokoroTTS`, cùng cấp với `.venv`, `kokoro-v1.0.onnx`, `voices-v1.0.bin`. Không xóa chương trình SAMPLE hoặc V2. Không cần tải lại mô hình. `config_V3_default.json` là cấu hình tham khảo, chương trình tạo `config.json` khi bấm Save settings.

Nhấp đúp `Run_V3.bat`. Nếu cần cài Edge TTS dự phòng (Kokoro không cần thư viện này), chạy:

```cmd
C:\Learn\English\KokoroTTS\.venv\Scripts\python.exe -m pip install edge-tts
```

Nếu thiếu imageio-ffmpeg: chạy tương tự với `imageio-ffmpeg`. Danh sách dependency trong `requirements_V3.txt` để tham khảo/cài môi trường mới; không bắt buộc cài lại những thư viện đã chạy được. Edge TTS cần Internet, không dùng Azure hoặc API key. Không có tự động chuyển sang Edge khi Kokoro lỗi.

## Kiểm tra lần đầu

1. Chọn `W01-D01_SAMPLE.json` trong dropdown, đây là chính dữ liệu SAMPLE 47 lượt cũ, dùng để so sánh. Chọn Kokoro ONNX, Speaker 1 = am_fenrir (dev), Speaker 2 = am_michael (lead). Đổi lại hai giọng nếu muốn giữ vai cũ. Preview 1/2 tạo mẫu riêng và phát trên Windows.
2. Giữ mặc định MP3, MP4, SRT, TXT; đánh dấu WAV nếu muốn đủ 8 file. Default subtitle Off hoặc EN/Bilingual theo ý muốn. MP4 luôn chứa cả ba track. Một số player có thể tự chọn track dù đặt Off.
3. Generate, chờ Done, Open output. Kết quả trong `output\W01-D01\YYYYMMDD_HHMMSS_SAMPLE\`. Mỗi lần tạo có thư mục riêng. Cancel dừng sau lượt Kokoro đang chạy (không ngắt inference giữa chừng); FFmpeg có thể dừng trong lúc encode. Cache đã tạo có thể được giữ sau khi hủy.
4. Chọn `W01-D02_TECH_TEST.json` rồi Generate để xác nhận cùng chương trình đọc bài khác mà không sửa code. Đây chỉ là dữ liệu kỹ thuật 4 lượt, không phải bài W01-D02 đầy đủ, không phải bằng chứng học tập.
5. Save settings để lưu tùy chọn. Đóng/mở lại để kiểm tra.

## Sử dụng hằng ngày

Sau khi V3 được xác nhận và hướng dẫn Project được cập nhật, yêu cầu CLASS_02 `GYM_LISTENING Wxx-Dyy` để nhận JSON mới theo `lesson_schema.json`. Lưu vào `lessons` rồi Refresh lessons hoặc dùng Browse. Không sửa mã nguồn. Chế độ SAMPLE 3–5 phút, FULL 20–30 phút là mục tiêu nội dung; chương trình báo thời lượng đo được, không tự thêm audio để đạt mục tiêu.

CLI tùy chọn: `Run_V3.bat --lesson lessons\W01-D01_SAMPLE.json --dry-run`.

## JSON contract

Schema version 1 tương thích SAMPLE cũ: lesson_id, title, mode, target_minutes (tùy chọn), voices (object vai -> tên giọng), turns (scene, speaker, en, vi, speed, pause). Vai thứ nhất và thứ hai theo thứ tự khai báo trong voices được map sang Speaker 1/2 từ GUI. Vai bổ sung dùng giọng JSON nếu phù hợp engine, nếu không dùng Speaker 2. Speed multiplier nhân với speed từng lượt, giới hạn 0.7–1.3. Pause GUI chỉ là fallback nếu lượt không có pause; không ghi đè pause theo giáo trình. `mode` chứa `sample` thì tên kết quả có SAMPLE, còn lại FULL. JSON schema là tài liệu hợp đồng; runtime có kiểm tra các trường chính và quan hệ speaker, không chạy JSON Schema validator đầy đủ.

Conversation preprocessing hiện chỉ chuẩn hóa khoảng trắng; giữ nguyên câu và dấu câu để subtitle khớp nội dung. Tác giả JSON nên viết dạng rút gọn tự nhiên và gộp câu cùng người nói thành một lượt hợp lý. Timestamp theo lượt, không phải từng từ. Không có emotion/style control trực tiếp. Cache lưu PCM theo engine, model file identity, text, voice, speed; có thể xóa thư mục cache khi không chạy chương trình để giải phóng dung lượng. Không phải cache tự động giới hạn dung lượng.

## Kiểm thử và giới hạn

Đã kiểm tra cú pháp, dry-run cả hai JSON, GUI khởi động với Tcl/Tk trong môi trường Linux, render giả lập bằng NumPy và FFmpeg (8 file, 3 subtitle tracks), render lại dùng cache và tạo thư mục riêng. Chưa chạy Kokoro thật, Edge thật, file BAT/GUI Windows, voice preview hoặc thao tác Cancel thực tế trên máy học viên. Không khẳng định chất lượng hội thoại cải thiện chỉ vì thay đổi kiến trúc. Không thay đổi Project Instructions hoặc tiến độ học tập.
