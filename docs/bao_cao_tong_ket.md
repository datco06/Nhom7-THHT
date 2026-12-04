# BÁO CÁO BÀI TẬP LỚN

## TÍCH HỢP CÁC PHÂN HỆ NGHIỆP VỤ TRONG HỆ THỐNG ERP THU NHỎ (MINIERP)

**Học phần:** Nhập môn tích hợp hệ thống (RIPT1305)  
**Chủ đề:** 08 – Tích hợp các phân hệ nghiệp vụ trong hệ thống ERP thu nhỏ  
**Đơn vị:** Học viện Công nghệ Bưu chính Viễn thông (PTIT)  
**Nhóm:** 03 thành viên  
**Mã nguồn:** [datco06/Nhom7-THHT](https://github.com/datco06/Nhom7-THHT)  
**Giảng viên hướng dẫn:** ........................................................  
**Sinh viên thực hiện:** ........................................................  
**Lớp:** ........................................................  
**Thời gian thực hiện:** ........................................................  

> **Ghi chú hoàn thiện trước khi nộp:** Điền tên thành viên, lớp, giảng viên, ngày tháng; chèn các hình ảnh thực tế tại những vị trí được gợi ý; rà soát số liệu và phiên bản chạy tại thời điểm bảo vệ. Nội dung kết quả kiểm thử trong báo cáo tổng hợp thông tin đã cung cấp và bằng chứng kiểm thử được ghi nhận trong kho mã nguồn. Không thay các kết quả bằng số liệu minh họa nếu chưa chạy lại hệ thống.

---

## TÓM TẮT

Báo cáo trình bày quá trình phân tích, thiết kế, xây dựng và kiểm thử MiniERP – hệ thống ERP thu nhỏ mô phỏng hoạt động bán thiết bị điện tử. Hệ thống tích hợp bốn phân hệ nghiệp vụ gồm Bán hàng (Sales), Kho hàng (Inventory), Hóa đơn (Invoice) và Thanh toán (Payment), cùng Integration Service làm đầu mối điều phối. Người dùng thao tác trên Web Dashboard; các dịch vụ backend giao tiếp qua HTTP/REST và JSON; mỗi dịch vụ quản lý cơ sở dữ liệu SQLite riêng.

Quy trình xuyên suốt bắt đầu từ tạo đơn hàng, xác minh khách hàng và sản phẩm, kiểm tra và xuất kho, lập hóa đơn chưa thanh toán, tiếp nhận giao dịch thanh toán giả lập, rồi cập nhật kết quả thanh toán khi giao dịch được xác nhận hợp lệ. Hệ thống áp dụng các quy tắc như số lượng nguyên dương, không bán vượt tồn, giá và tổng tiền được xác định phía backend, hóa đơn chỉ được lập sau khi đơn hàng được xác nhận và xuất kho thành công, thanh toán phải khớp tổng tiền, mã giao dịch phải duy nhất, và thao tác lặp được kiểm soát bằng idempotency.

Kiến trúc kết hợp Three-Tier Architecture, Hub & Spoke và Database per Service. Integration Service đóng vai trò cổng API cho frontend, điều phối quy trình liên dịch vụ, ghi nhật ký, quản lý trạng thái workflow và xử lý bù trừ/khôi phục cho các tình huống phù hợp. Hệ thống dùng Python 3.11+, FastAPI, Uvicorn, SQLite, HTTPX, Pydantic, HTML, CSS, JavaScript, Pytest và Postman.

Theo bảng nghiệm thu backend trong repository, các hạng mục kiến trúc, cơ sở dữ liệu, các service, workflow, ghi log/đối soát và kiểm thử được đánh dấu PASS; bộ kiểm thử Pytest được ghi nhận **101 passed**. Báo cáo kiểm thử cung cấp kèm theo cũng ghi nhận các kiểm tra chức năng và tình huống ngoại lệ như thiếu tồn kho, thanh toán sai số tiền và Inventory Service ngừng hoạt động. Đây là mô hình học tập dùng dữ liệu giả lập, không phải hệ thống ERP thương mại hoặc cổng thanh toán thật.

**Từ khóa:** ERP, tích hợp hệ thống, MiniERP, REST API, FastAPI, Hub & Spoke, SQLite, Saga, idempotency, kiểm thử end-to-end.

---

## MỤC LỤC

1. [Chương 1. Giới thiệu đề tài và đặt vấn đề](#chương-1-giới-thiệu-đề-tài-và-đặt-vấn-đề)
2. [Chương 2. Cơ sở lý thuyết ERP và tích hợp hệ thống](#chương-2-cơ-sở-lý-thuyết-erp-và-tích-hợp-hệ-thống)
3. [Chương 3. Phân tích yêu cầu và quy trình nghiệp vụ](#chương-3-phân-tích-yêu-cầu-và-quy-trình-nghiệp-vụ)
4. [Chương 4. Kiến trúc ba tầng và cơ sở dữ liệu](#chương-4-kiến-trúc-ba-tầng-và-cơ-sở-dữ-liệu)
5. [Chương 5. Xây dựng và tích hợp các phân hệ ERP](#chương-5-xây-dựng-và-tích-hợp-các-phân-hệ-erp)
6. [Chương 6. Kiểm thử, trình diễn và đánh giá](#chương-6-kiểm-thử-trình-diễn-và-đánh-giá)
7. [Chương 7. Kết luận và hướng phát triển](#chương-7-kết-luận-và-hướng-phát-triển)
8. [Tài liệu tham khảo và phụ lục](#tài-liệu-tham-khảo-và-phụ-lục)

---

# CHƯƠNG 1. GIỚI THIỆU ĐỀ TÀI VÀ ĐẶT VẤN ĐỀ

## 1.1. Bối cảnh

Trong doanh nghiệp, các hoạt động bán hàng, quản lý kho, lập hóa đơn và thu tiền có quan hệ phụ thuộc chặt chẽ. Nếu mỗi bộ phận sử dụng một công cụ độc lập và nhập liệu thủ công, cùng một thông tin có thể được ghi nhận nhiều lần, không đồng nhất hoặc cập nhật chậm. Nhân viên bán hàng có thể xác nhận đơn khi kho không còn đủ hàng; kế toán có thể lập hóa đơn không khớp đơn; bộ phận thu tiền có thể ghi nhận trạng thái thanh toán không có căn cứ. Các vấn đề này tạo ra các “ốc đảo dữ liệu” (Data Silos), làm giảm khả năng kiểm soát và truy vết quy trình.

MiniERP được xây dựng như một mô hình thu nhỏ nhằm minh họa cách các phân hệ nghiệp vụ độc lập trao đổi dữ liệu qua API, phối hợp thành một quy trình thống nhất. Bối cảnh giả lập là doanh nghiệp kinh doanh thiết bị điện tử, sử dụng dữ liệu mẫu, giao dịch thanh toán mô phỏng và triển khai trên localhost.

## 1.2. Lý do chọn đề tài

Đề tài phù hợp với học phần Nhập môn tích hợp hệ thống vì cho phép vận dụng cả khía cạnh nghiệp vụ và kỹ thuật: phân tích quy trình liên phòng ban; thiết kế hợp đồng dữ liệu; trao đổi REST/JSON; điều phối nhiều service; quản lý trạng thái, lỗi và tính nhất quán; kiểm thử tình huống thành công lẫn thất bại. Nhóm lựa chọn xây dựng ERP mẫu thay vì tùy biến Odoo Community để chủ động thể hiện luồng tích hợp, API, dữ liệu và trách nhiệm của từng phân hệ.

## 1.3. Mục tiêu

1. Xây dựng ứng dụng web minh họa các chức năng bán hàng, kho, hóa đơn và thanh toán.
2. Tách các phân hệ nghiệp vụ thành những dịch vụ có thể khởi động và kiểm thử độc lập.
3. Tạo quy trình đầu-cuối có ít nhất ba bước nghiệp vụ và dữ liệu được liên kết xuyên suốt bằng mã định danh.
4. Áp dụng kiến trúc ba tầng, mô hình Hub & Spoke và giao tiếp HTTP/REST với JSON.
5. Thực thi quy tắc nghiệp vụ, kiểm soát dữ liệu không hợp lệ, lỗi dịch vụ, yêu cầu lặp và giao dịch đồng thời.
6. Cung cấp nhật ký, trạng thái dịch vụ, hướng dẫn chạy, dữ liệu giả lập và bộ kiểm thử để có thể trình diễn, kiểm chứng.

## 1.4. Phạm vi đề tài

### Trong phạm vi

- Quản lý khách hàng và đơn hàng.
- Quản lý danh mục sản phẩm, tồn kho, nhập/xuất/hoàn kho và biến động kho.
- Tạo, tra cứu và quản lý trạng thái hóa đơn.
- Ghi nhận thanh toán giả lập, kiểm tra số tiền, mã giao dịch và trạng thái hóa đơn.
- Điều phối workflow đặt hàng/thanh toán qua Integration Service.
- Dashboard, trạng thái dịch vụ, nhật ký tích hợp và đối soát dữ liệu ở mức phục vụ demo.
- Kiểm thử đơn vị, API/tích hợp, đầu-cuối, dữ liệu lỗi và một số trường hợp đồng thời.

### Ngoài phạm vi

- Kết nối ngân hàng, cổng thanh toán, hóa đơn điện tử hoặc hệ thống kế toán thật.
- Bảo mật, phân quyền đa vai trò và vận hành quy mô sản xuất ở mức đầy đủ.
- Tối ưu phân tán, triển khai đa vùng, cơ chế message broker bất đồng bộ hoặc khả năng chịu tải cao.
- Dữ liệu khách hàng/sản phẩm thật; mọi dữ liệu mẫu chỉ phục vụ học tập.

## 1.5. Đối tượng và người dùng

- Nhân viên bán hàng: tạo đơn và tra cứu đơn hàng/khách hàng.
- Nhân viên kho: theo dõi sản phẩm, tồn kho và biến động.
- Nhân viên kế toán: tra cứu hóa đơn, trạng thái công nợ và khoản đã thu.
- Người kiểm thử/quản trị demo: kiểm tra trạng thái service, nhật ký tích hợp và các tình huống lỗi.

## 1.6. Phương pháp thực hiện

Nhóm phân tích đề bài và quy trình nghiệp vụ trước, thống nhất API contract, trạng thái và quy tắc dữ liệu, sau đó phát triển các dịch vụ và giao diện theo cấu phần. Các thành phần được tích hợp dần qua HTTP/JSON. Kiểm thử được tổ chức theo nhiều mức: unit, API/integration, end-to-end và kiểm thử thủ công qua Postman/giao diện. Hệ thống được chạy lại bằng script khởi động để phục vụ demo và thu thập bằng chứng.

## 1.7. Kết quả hướng tới

Sản phẩm gồm mã nguồn và cấu hình, các service backend, giao diện web, dữ liệu mẫu, script chạy, tài liệu API/kiến trúc/quy trình, bộ test và báo cáo. Kết quả quan trọng không chỉ là từng màn hình riêng lẻ mà là chứng minh dữ liệu có thể đi qua các phân hệ theo một workflow, có xử lý lỗi và có thể truy vết.

---

# CHƯƠNG 2. CƠ SỞ LÝ THUYẾT ERP VÀ TÍCH HỢP HỆ THỐNG

## 2.1. Khái niệm ERP

ERP (Enterprise Resource Planning – hoạch định nguồn lực doanh nghiệp) là cách tiếp cận tổ chức các chức năng và dữ liệu nghiệp vụ trong một hệ thống có tính phối hợp. Thay vì từng phòng ban quản lý dữ liệu tách biệt, ERP chuẩn hóa các đối tượng và quy trình để thông tin được sử dụng nhất quán giữa các bộ phận.

Trong MiniERP, đơn hàng, sản phẩm, tồn kho, hóa đơn và giao dịch thanh toán liên kết thành luồng nghiệp vụ. Một đơn bán thành công phải có tham chiếu tới khách hàng và sản phẩm; kho ghi nhận lượng hàng xuất; hóa đơn truy về đơn hàng; thanh toán truy về hóa đơn. Mục tiêu mô hình là minh họa tích hợp chứ không bao quát toàn bộ nghiệp vụ của ERP doanh nghiệp.

## 2.2. Phân hệ, chức năng và quy trình nghiệp vụ

- **Phân hệ (module/service):** một nhóm trách nhiệm nghiệp vụ, ví dụ Inventory chịu trách nhiệm về sản phẩm và tồn kho.
- **Business Function:** thao tác đơn lẻ như kiểm tra tồn, xuất kho, tạo hóa đơn, xác nhận thanh toán.
- **Business Process:** chuỗi các chức năng phối hợp để đạt mục tiêu, ví dụ xử lý đơn hàng từ lúc tiếp nhận đến khi thanh toán.

Một chức năng có thể hoạt động riêng, nhưng giá trị tích hợp thể hiện ở quy trình nhiều phân hệ. Integration Service điều phối trình tự và chuyển dữ liệu cần thiết giữa các service.

## 2.3. Tích hợp logic và tích hợp vật lý

- **Tích hợp logic (Logical Integration):** xác định hệ thống nào trao đổi dữ liệu nào, quan hệ định danh ra sao, bước nào phụ thuộc bước nào và cần bảo toàn quy tắc nào; không phụ thuộc giao thức cụ thể.
- **Tích hợp vật lý (Physical Integration):** thực hiện sự trao đổi bằng công nghệ cụ thể. MiniERP sử dụng HTTP, REST API, JSON, FastAPI và SQLite.

Hai lớp cần được thiết kế đồng bộ: API vật lý phải phản ánh đúng quy trình logic và không làm suy yếu các quy tắc nghiệp vụ.

## 2.4. Kiến trúc Three-Tier

1. **Presentation Layer:** giao diện web tiếp nhận thao tác và hiển thị kết quả.
2. **Business Logic Layer:** API gateway và các service thực thi quy tắc, điều phối quy trình.
3. **Data Layer:** cơ sở dữ liệu lưu trữ dữ liệu nghiệp vụ và nhật ký.

Phân tầng giúp hạn chế giao diện truy cập trực tiếp dữ liệu, tách biệt trách nhiệm, hỗ trợ kiểm thử và thay đổi từng thành phần. Trong MiniERP, frontend chỉ gọi Integration Service; service truy cập cơ sở dữ liệu do mình sở hữu.

## 2.5. Mô hình Hub & Spoke và Middleware

Integration Service là **Hub**, các service nghiệp vụ là **Spoke**. Hub tiếp nhận public API từ frontend, gọi các internal API, điều phối quy trình, chuẩn hóa lỗi và lưu nhật ký. Các Spoke không gọi trực tiếp cơ sở dữ liệu của nhau. Cách tổ chức này giảm phụ thuộc điểm-điểm và tạo một nơi thống nhất để thực thi workflow.

Integration Service cũng đảm nhiệm vai trò middleware ở phạm vi demo: định tuyến yêu cầu, giao tiếp request–response, truyền correlation/idempotency key, ghi nhận kết quả từng bước, hỗ trợ phục hồi/đối soát.

## 2.6. REST, HTTP và JSON

REST API cung cấp tài nguyên/thao tác qua HTTP method và endpoint. JSON được dùng làm định dạng trao đổi, tên trường theo `snake_case`; tiền tệ truyền dạng số nguyên VNĐ để tránh sai số dấu phẩy động. HTTP status thể hiện nhóm kết quả: 2xx thành công, 4xx yêu cầu hoặc quy tắc nghiệp vụ không hợp lệ, 5xx sự cố hệ thống/dịch vụ phụ thuộc. API contract cần quy định endpoint, schema, status, mã lỗi, trạng thái và ý nghĩa trường dữ liệu trước khi các thành phần tích hợp.

## 2.7. Tích hợp đồng bộ và tính nhất quán

Giao tiếp chính trong MiniERP là synchronous request–response: Integration Service gọi service phụ thuộc và chờ phản hồi. Cách này dễ theo dõi trong demo nhưng workflow có thể kéo dài theo thời gian phản hồi của các service, đồng thời phải xử lý timeout, lỗi kết nối và kết quả chưa rõ.

Vì mỗi service sở hữu database riêng, không thể dựa vào một transaction SQL xuyên nhiều cơ sở dữ liệu. Tính nhất quán được quản lý ở cấp quy trình bằng trạng thái, thao tác idempotent, nhật ký, đối soát và bù trừ phù hợp. Tư tưởng Saga cho phép ghi nhận các bước đã hoàn tất và thực hiện hành động bù trừ (ví dụ hoàn kho) nếu bước sau thất bại. Bù trừ là thao tác nghiệp vụ mới, không xóa lịch sử đã xảy ra.

## 2.8. Idempotency, transaction và kiểm soát đồng thời

- **Idempotency:** gửi lại cùng một yêu cầu với cùng khóa và cùng nội dung không được tạo hiệu ứng nghiệp vụ lần thứ hai. Áp dụng cho đặt hàng, thanh toán và thao tác kho.
- **Transaction cục bộ:** các cập nhật nằm trong một service/database được thực hiện nguyên tử; lỗi giữa chừng phải rollback.
- **Kiểm soát đồng thời:** khi hai yêu cầu cùng tranh chấp tồn kho hoặc một hóa đơn, cần đảm bảo không bán vượt lượng có, không có nhiều thanh toán SUCCESS cho cùng hóa đơn.
- **Unique constraint/index:** dùng làm lớp bảo vệ cuối ở database cho mã giao dịch và các điều kiện duy nhất.

Các cơ chế này giảm nguy cơ bấm nút nhiều lần, retry sau timeout hoặc hai yêu cầu đồng thời gây dữ liệu trùng/âm kho.

## 2.9. Nguyên tắc CONNECT – COORDINATE – CONSISTENT

- **CONNECT:** thiết lập API và kết nối giữa frontend, Integration Service và service nghiệp vụ.
- **COORDINATE:** điều phối thứ tự thực thi và phản ứng với kết quả/lỗi.
- **CONSISTENT:** bảo vệ các bất biến nghiệp vụ và khả năng đối chiếu dữ liệu giữa đơn hàng, kho, hóa đơn và thanh toán.

Đây là tiêu chí xuyên suốt để đánh giá kết quả đề tài.

---

# CHƯƠNG 3. PHÂN TÍCH YÊU CẦU VÀ QUY TRÌNH NGHIỆP VỤ

## 3.1. Bài toán nghiệp vụ

MiniERP mô phỏng doanh nghiệp có các bộ phận bán hàng, kho và kế toán. Khi chưa tích hợp, dữ liệu đơn hàng có thể phải nhập lại ở kho và kế toán; cập nhật tồn kho chậm; hóa đơn và thanh toán khó đối chiếu. Hệ thống đề xuất tạo một luồng dữ liệu liên tục: Sales tạo đơn, Inventory quyết định khả năng đáp ứng và ghi nhận xuất kho, Invoice tạo nghĩa vụ thanh toán, Payment tiếp nhận giao dịch, Integration Service điều phối và ghi log.

## 3.2. Tác nhân

| Tác nhân | Vai trò |
|---|---|
| Nhân viên/người dùng | Tạo đơn, tra cứu dữ liệu, thao tác thanh toán giả lập trên giao diện |
| Frontend | Thu thập dữ liệu đầu vào, gọi public API, hiển thị kết quả và lỗi |
| Integration Service | Cổng API và bộ điều phối workflow |
| Sales Service | Quản lý khách hàng, đơn hàng, chi tiết và trạng thái đơn |
| Inventory Service | Danh mục sản phẩm, kiểm kho, nhập/xuất/hoàn kho |
| Invoice Service | Tạo, tra cứu, hủy hóa đơn và cập nhật trạng thái thanh toán |
| Payment Service | Kiểm tra và lưu giao dịch thanh toán giả lập |

## 3.3. Yêu cầu chức năng

### Bán hàng
- Tạo, liệt kê và tra cứu khách hàng/đơn hàng.
- Kiểm tra dữ liệu bắt buộc và khách hàng tồn tại/đang hoạt động.
- Lưu các dòng sản phẩm, số lượng, đơn giá được xác định phía backend và tổng tiền.
- Quản lý trạng thái đơn theo các chuyển đổi hợp lệ.

### Kho hàng
- Quản lý danh mục sản phẩm, giá, trạng thái hoạt động và tồn kho.
- Kiểm tra nhiều mặt hàng trước khi xuất.
- Nhập, xuất và hoàn kho; ghi stock movement.
- Từ chối số lượng không hợp lệ, sản phẩm không tồn tại và yêu cầu vượt tồn.

### Hóa đơn
- Tạo hóa đơn từ đơn đã được xác nhận theo workflow.
- Chống tạo lặp hóa đơn theo `order_id` trong phạm vi demo.
- Lưu tổng tiền và trạng thái thanh toán ban đầu UNPAID.
- Tra cứu hóa đơn và cập nhật kết quả thanh toán chỉ qua luồng xác nhận nội bộ.

### Thanh toán
- Tiếp nhận mã hóa đơn, mã giao dịch, số tiền, phương thức.
- Kiểm tra hóa đơn, số tiền và mã giao dịch.
- Ghi nhận trạng thái giao dịch và thời điểm xác nhận.
- Không ghi nhận trùng giao dịch; không tạo nhiều giao dịch SUCCESS cho cùng hóa đơn.

### Tích hợp và giao diện
- Frontend sử dụng public API tại Integration Service, không gọi trực tiếp các cổng service nghiệp vụ.
- Trả lỗi nhất quán, có mã lỗi và chi tiết phù hợp.
- Cung cấp dashboard, trạng thái dịch vụ, nhật ký và khả năng tra cứu phục vụ demo/đối soát.

## 3.4. Yêu cầu phi chức năng

- **Tách biệt trách nhiệm:** service có ranh giới nghiệp vụ và dữ liệu riêng.
- **Tính toàn vẹn:** không âm tồn kho; tiền và số lượng được kiểm tra; thao tác database có transaction.
- **Khả năng phục hồi:** hỗ trợ retry an toàn, idempotency, compensation/recovery ở workflow đã thiết kế.
- **Khả năng kiểm thử:** có unit, integration và E2E test; mỗi service có health/readiness phù hợp.
- **Dễ triển khai học tập:** chạy local bằng Python và script khởi động; cấu hình có thể điều chỉnh qua môi trường.
- **Khả năng truy vết:** lưu correlation ID, trạng thái bước tích hợp và thông tin request/response phù hợp; dữ liệu nhạy cảm cần được lọc.
- **Giao diện:** có trạng thái tải, thành công, lỗi; không giả lập thành công bằng dữ liệu tĩnh khi backend không hoạt động.

## 3.5. Quy tắc nghiệp vụ

| Mã | Quy tắc |
|---|---|
| BR01 | Khách hàng và sản phẩm được tham chiếu phải tồn tại và đang hoạt động. |
| BR02 | Số lượng đặt/xuất/nhập là số nguyên dương. |
| BR03 | Không chấp nhận đặt mua vượt quá tồn kho khả dụng. |
| BR04 | Không để tồn kho âm; cập nhật tồn và ghi movement trong transaction cục bộ. |
| BR05 | Chỉ lập hóa đơn khi bước đơn hàng/xuất kho đã đạt điều kiện thành công. |
| BR06 | Một đơn hàng chỉ có một hóa đơn trong phạm vi demo; database và workflow phải ngăn tạo lặp. |
| BR07 | Hóa đơn mới có trạng thái thanh toán UNPAID. |
| BR08 | Số tiền xác nhận thanh toán phải bằng tổng tiền hóa đơn; backend là nguồn tin cậy. |
| BR09 | Mã giao dịch duy nhất; request lặp cùng nội dung không được cộng doanh thu lần hai. |
| BR10 | Nếu bước sau thất bại sau khi kho đã xuất, phải xác minh trạng thái trước khi bù trừ; không hoàn kho mù khi kết quả API chưa rõ. |
| BR11 | Các bước tích hợp quan trọng phải được ghi nhật ký và có thể truy vết/đối soát. |
| BR12 | Không tin đơn giá/tổng tiền do frontend tự tính; backend lấy giá tin cậy và tính tổng. |
| BR13 | Hóa đơn chỉ chuyển sang PAID sau khi Payment Service xác nhận giao dịch hợp lệ và workflow cập nhật hóa đơn thành công. |
| BR14 | Kiểm tra tồn và ghi nhận xuất kho phải an toàn trước yêu cầu đồng thời; thao tác cùng operation ID không được trừ kho nhiều lần. |

## 3.6. Quy trình đặt hàng

1. Người dùng chọn khách hàng, sản phẩm, số lượng trên frontend.
2. Frontend gửi `POST /api/orders` đến Integration Service, thường kèm `Idempotency-Key`.
3. Integration Service kiểm tra/khởi tạo tiến trình và gọi Sales Service tạo đơn cùng các dòng hàng; đơn giá được chụp từ dữ liệu backend.
4. Hub yêu cầu Inventory Service kiểm tra khả năng đáp ứng. Nếu thiếu hàng, workflow dừng, đơn được đánh dấu phù hợp (ví dụ CANCELLED/FAILED theo mô hình trạng thái), trả lỗi và không lập hóa đơn.
5. Nếu đủ hàng, Inventory Service xuất kho nguyên tử, tạo movement và nhận `operation_id` chống lặp.
6. Khi xuất kho thành công, Integration Service yêu cầu Invoice Service tạo hóa đơn. Hóa đơn có trạng thái thanh toán UNPAID.
7. Hub cập nhật trạng thái đơn tương ứng và trả mã đơn, tổng tiền cùng thông tin hóa đơn về giao diện.
8. Nếu bước lập hóa đơn gặp lỗi sau xuất kho, workflow cần ghi nhận trạng thái, kiểm tra tính xác định của kết quả và thực hiện bù trừ/khôi phục khi điều kiện phù hợp.

### Ví dụ nghiệp vụ

Khách hàng KH001 đặt 3 sản phẩm SP001, giá giả lập 250.000 VNĐ/sản phẩm. Nếu tồn kho là 50 và đơn được xác nhận, lượng tồn sau xuất kho là 47; tổng tiền đơn/hóa đơn là 750.000 VNĐ; hóa đơn bắt đầu UNPAID. Sau khi xác nhận giao dịch thanh toán đúng 750.000 VNĐ, trạng thái thanh toán của hóa đơn chuyển PAID.

## 3.7. Quy trình thanh toán

1. Người dùng cung cấp mã hóa đơn, mã giao dịch, số tiền và phương thức (CASH/BANK_TRANSFER theo cấu hình nghiệp vụ).
2. Frontend gửi yêu cầu xác nhận tới Integration Service, có idempotency key.
3. Hub truy vấn hóa đơn, xác nhận hóa đơn có thể thanh toán và lấy tổng tiền chuẩn từ Invoice Service.
4. Nếu số tiền không khớp, trả lỗi `PAYMENT_AMOUNT_MISMATCH`; không chuyển hóa đơn sang PAID.
5. Nếu hợp lệ, Payment Service ghi giao dịch SUCCESS với mã giao dịch duy nhất và điều kiện chống nhiều giao dịch thành công trên cùng hóa đơn.
6. Sau khi xác nhận thanh toán thành công, Integration Service gọi Invoice Service cập nhật trạng thái thanh toán và cập nhật trạng thái đơn nếu quy trình yêu cầu.
7. Kết quả, correlation ID và các bước workflow được ghi log để tra cứu.

> **Lưu ý về trạng thái:** cần phân biệt trạng thái vòng đời hóa đơn (ví dụ ACTIVE/CANCELLED) với trạng thái thanh toán (UNPAID/PAID). Trong API/repository, các trường có thể biểu diễn hai khía cạnh này riêng biệt; không đồng nhất `invoice_status` và `payment_status` khi diễn giải kết quả.

## 3.8. Luồng lỗi và bù trừ

- **Thiếu hàng:** trả `INSUFFICIENT_STOCK`; không tạo hóa đơn, không phát sinh xuất kho thành công.
- **Inventory Service không khả dụng:** dừng workflow, trả `SERVICE_UNAVAILABLE` hoặc timeout tương ứng; không tiếp tục lập hóa đơn khi chưa có xác nhận xuất kho.
- **Invoice Service lỗi sau xuất kho:** workflow lưu trạng thái chưa hoàn tất; thực hiện tra cứu/đối soát và hoàn kho nếu chắc chắn thao tác trước đó đã thành công và bù trừ là phù hợp.
- **Thanh toán sai tiền:** trả `PAYMENT_AMOUNT_MISMATCH`; giao dịch không được xác nhận thành công và hóa đơn vẫn UNPAID.
- **Mã giao dịch trùng:** phát lại cùng nội dung có thể trả lại kết quả cũ theo idempotency; cùng mã nhưng khác nội dung trả xung đột; không ghi nhận hai lần.
- **Lỗi không rõ kết quả/timeout:** tra cứu trạng thái theo workflow/operation trước khi thử lại hoặc bù trừ.

---

# CHƯƠNG 4. KIẾN TRÚC BA TẦNG VÀ CƠ SỞ DỮ LIỆU

## 4.1. Tổng quan kiến trúc

MiniERP áp dụng Three-Tier Architecture đồng thời sử dụng Hub & Spoke cho tích hợp và Database per Service cho lưu trữ. Các dịch vụ chạy trên cùng máy localhost trong cấu hình demo, nhưng tách tiến trình và cổng để thể hiện ranh giới dịch vụ.

```text
┌─────────────────────────────────────────────────────────────┐
│ Tầng 1 – Presentation                                       │
│ Web Dashboard: HTML / CSS / JavaScript – http://127.0.0.1:3000│
└───────────────────────────┬─────────────────────────────────┘
                            │ HTTP/JSON – Public API (/api/*)
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ Tầng 2 – Business Logic / Integration                        │
│ Integration Service (Hub/API Gateway) – :8000                │
└──────────┬───────────┬────────────┬─────────────┬────────────┘
           │ HTTP/JSON │            │             │
           ▼           ▼            ▼             ▼
       Sales :8001  Inventory :8002 Invoice :8003 Payment :8004
           │           │            │             │
           ▼           ▼            ▼             ▼
        sales.db    inventory.db  invoice.db   payment.db
           └─────── integration.db / nhật ký, workflow ───────┘
                         Tầng 3 – Data
```

Frontend chỉ gọi cổng 8000. Integration Service gọi Internal API trên các cổng 8001–8004. Các service không truy cập trực tiếp database của nhau; các tham chiếu xuyên service được quản lý qua mã định danh và API, không dùng khóa ngoại xuyên database.

## 4.2. Tầng Presentation

Frontend là ứng dụng web tĩnh sử dụng HTML5, CSS3 và JavaScript, được phục vụ trên cổng 3000. Các màn hình gồm Dashboard, bán hàng, kho, hóa đơn, thanh toán và nhật ký tích hợp. JavaScript đóng vai trò API client, gửi yêu cầu tới Integration Service, cập nhật giao diện theo phản hồi và hiển thị trạng thái lỗi. Frontend không tự quyết định giá/tổng tiền, không tự chuyển trạng thái nghiệp vụ và không truy cập database.

## 4.3. Tầng Business Logic

- **Integration Service (:8000):** public API, điều phối Saga/workflow, quản lý idempotency và trạng thái tiến trình, gọi các internal API, chuẩn hóa phản hồi, ghi log, kiểm tra trạng thái và hỗ trợ đối soát/khôi phục.
- **Sales Service (:8001):** khách hàng, đơn, chi tiết đơn, tính tổng và trạng thái bán hàng.
- **Inventory Service (:8002):** sản phẩm, kiểm tra tồn, nhập/xuất/hoàn kho và lịch sử movement.
- **Invoice Service (:8003):** hóa đơn theo đơn hàng, tổng tiền, trạng thái hóa đơn/thanh toán.
- **Payment Service (:8004):** xác nhận giao dịch giả lập, đối chiếu số tiền, mã giao dịch và lịch sử thanh toán.

Mỗi service có API và mô hình dữ liệu riêng; validation ở API/schema và quy tắc ở service layer giúp không phụ thuộc vào giao diện.

## 4.4. Tầng Data và Database per Service

SQLite được chọn vì gọn, không cần máy chủ database riêng và phù hợp demo. Dữ liệu được lưu độc lập theo service dưới thư mục backend/data; file database không nhất thiết được đưa lên Git để tránh ghi dữ liệu chạy vào repository. Integration Service cũng có vùng dữ liệu phục vụ log/workflow/idempotency.

Các bảng/nhóm thực thể logic chính:

| Nhóm dữ liệu | Thuộc tính/ý nghĩa chính | Chủ sở hữu |
|---|---|---|
| Customers | Mã khách hàng, họ tên, liên hệ, trạng thái, thời điểm tạo/cập nhật | Sales |
| Orders | Mã đơn, khách hàng, tổng tiền, trạng thái, ghi chú/thời gian | Sales |
| Order items | Mã đơn, sản phẩm, số lượng, đơn giá chụp tại thời điểm đặt, thành tiền | Sales |
| Products | Mã sản phẩm/SKU, tên, nhóm, giá, số lượng tồn, trạng thái | Inventory |
| Stock movements | Mã thao tác, đơn, sản phẩm, số lượng, loại IMPORT/EXPORT/RESTORE, thời gian | Inventory |
| Invoices | Mã hóa đơn, mã đơn, tổng tiền, trạng thái vòng đời và trạng thái thanh toán | Invoice |
| Payments | Mã thanh toán, mã giao dịch, hóa đơn, đơn, số tiền, phương thức, trạng thái, thời điểm xác nhận | Payment |
| Integration logs/workflows | correlation ID, nguồn/đích, bước, trạng thái, payload đã lọc, lỗi/thời gian | Integration |

Từ điển và schema chi tiết nên được đối chiếu với `docs/database_design.md` và `docs/data_dictionary.md` trong repository khi hoàn thiện phụ lục. Các tên trên mô tả mô hình logic, không thay thế tên cột chính xác của từng bản migration/schema.

## 4.5. Quan hệ dữ liệu

- Một khách hàng có thể có nhiều đơn hàng (Customers 1–N Orders).
- Một đơn có một hoặc nhiều dòng hàng; một sản phẩm có thể xuất hiện trong nhiều dòng đơn (Orders 1–N Order_Items; Products 1–N Order_Items).
- Một đơn chỉ có một hóa đơn trong phạm vi demo (Orders 1–1 Invoices).
- Hóa đơn có thể có lịch sử các lần thử thanh toán, nhưng tối đa một giao dịch SUCCESS cho một hóa đơn trong mô hình hiện tại.
- Đơn hàng liên kết với stock movements qua `order_id`; mã định danh là tham chiếu logic giữa các database.

Do không có khóa ngoại xuyên database, Integration Service và service sở hữu dữ liệu chịu trách nhiệm xác thực tham chiếu. Các ràng buộc trong từng database bảo vệ bất biến cục bộ.

## 4.6. Giao tiếp và hợp đồng API

Public API được cung cấp qua cổng 8000 với tiền tố `/api/`; Internal API dùng tiền tố `/internal/` trên cổng service tương ứng. Dữ liệu JSON UTF-8, trường `snake_case`, tiền VNĐ là số nguyên, thời gian theo ISO 8601 UTC. Response thành công và lỗi có cấu trúc thống nhất, có thể mang `correlation_id`.

Một số API chính theo tài liệu backend bàn giao:

| Chức năng | Public API (Integration :8000) |
|---|---|
| Dashboard | `GET /api/dashboard/summary`, `GET /api/dashboard/recent-orders`, API trạng thái service |
| Khách hàng | `GET /api/customers`, `GET /api/customers/{id}`, `POST /api/customers` |
| Sản phẩm/kho | `GET /api/products`, `GET /api/products/{id}`, `POST /api/products`, `POST /api/inventory/import`, tra cứu log kho |
| Đơn hàng | `GET /api/orders`, `POST /api/orders`, `GET /api/orders/{id}`, hủy đơn theo hỗ trợ của API |
| Hóa đơn | `GET /api/invoices`, `GET /api/invoices/{id}` |
| Thanh toán | `GET /api/payments`, `POST /api/payments/confirm` |
| Theo dõi tích hợp | `GET /api/integration/logs`, `GET /api/integration/workflows`, tra cứu chi tiết theo ID |

Danh mục endpoint thực tế cần căn cứ API docs đang chạy và `docs/backend_handover.md`; một số tài liệu thiết kế ban đầu có endpoint trạng thái PLANNED hoặc tên khác với API được hoàn thiện sau đó.

## 4.7. Mã lỗi và phản hồi

Các mã lỗi nghiệp vụ đã chuẩn hóa trong tài liệu gồm `VALIDATION_ERROR`, `CUSTOMER_NOT_FOUND`, `PRODUCT_NOT_FOUND`, `INVALID_QUANTITY`, `INSUFFICIENT_STOCK`, `ORDER_NOT_FOUND`, `INVOICE_NOT_FOUND`, `PAYMENT_AMOUNT_MISMATCH`, `DUPLICATE_TRANSACTION`, `IDEMPOTENCY_CONFLICT`, `INVOICE_ALREADY_PAID`, `SERVICE_UNAVAILABLE`, `SERVICE_TIMEOUT`, `WORKFLOW_IN_PROGRESS`, `WORKFLOW_FAILED` và `INTERNAL_ERROR`.

Frontend dựa trên HTTP status và `error.code` để hiển thị hướng xử lý. Lỗi phải đủ rõ để người dùng hiểu vấn đề nhưng không làm lộ thông tin nhạy cảm hoặc chi tiết nội bộ không cần thiết.

## 4.8. Bảo đảm dữ liệu và bảo mật ở phạm vi đề tài

Các biện pháp đã thiết kế/kiểm chứng gồm database tách theo service, transaction cục bộ, kiểm tra dữ liệu, ràng buộc duy nhất, idempotency, chống xuất kho vượt lượng, ghi log, đối soát và lọc dữ liệu nhạy cảm trong log. Vì đây là ứng dụng chạy local cho mục đích học tập, hệ thống chưa được xem là sẵn sàng cho Internet hoặc môi trường sản xuất. Cần bổ sung xác thực, phân quyền, TLS, quản lý bí mật, giới hạn tốc độ, backup/restore và chính sách lưu trữ dữ liệu trước khi mở rộng.

---

# CHƯƠNG 5. XÂY DỰNG VÀ TÍCH HỢP CÁC PHÂN HỆ ERP

## 5.1. Công nghệ và cấu trúc dự án

| Thành phần | Công nghệ/vai trò |
|---|---|
| Ngôn ngữ backend | Python 3.11 trở lên |
| API framework | FastAPI; Uvicorn làm ASGI server |
| Kiểm tra dữ liệu | Pydantic và cấu hình pydantic-settings |
| HTTP client | HTTPX để gọi service |
| Cơ sở dữ liệu | SQLite, mỗi service sở hữu file riêng |
| Frontend | HTML5, CSS3, JavaScript thuần |
| Kiểm thử | Pytest, HTTPX/ASGITransport, Postman theo bằng chứng được cung cấp |
| Khởi chạy | `start.py`, script khởi tạo và nạp dữ liệu mẫu |
| Mã nguồn/tài liệu | Git, GitHub, Markdown |

Cấu trúc repository chính:

```text
Nhom7-THHT/
├── backend/
│   ├── integration_service/
│   ├── sales_service/
│   ├── inventory_service/
│   ├── invoice_service/
│   ├── payment_service/
│   ├── common/
│   ├── data/
│   └── requirements.txt
├── frontend/
├── tests/                 # unit, integration, end-to-end
├── scripts/               # khởi tạo DB và dữ liệu mẫu
├── postman/
├── docs/
├── screenshots/
├── start.py
└── README.md
```

## 5.2. Sales Service

Sales Service chịu trách nhiệm về dữ liệu khách hàng và đơn bán. Khi nhận lệnh tạo đơn, backend kiểm tra dữ liệu, tham chiếu khách hàng, các dòng hàng và số lượng; đơn giá được lấy từ dữ liệu đáng tin cậy/chụp tại thời điểm giao dịch thay vì tin giá do trình duyệt gửi. Tổng tiền được tính phía backend. Đơn có mã riêng và trạng thái theo vòng đời; khi bước sau không thể hoàn tất, Integration Service phối hợp cập nhật trạng thái nghiệp vụ phù hợp.

Ranh giới này giúp Inventory không phải quản lý đơn hàng, còn Sales không tự sửa tồn kho. Hai phân hệ liên kết qua `order_id` và API.

## 5.3. Inventory Service

Inventory Service quản lý sản phẩm, lượng tồn và lịch sử movement. Các thao tác chính gồm truy vấn sản phẩm, kiểm tra tồn, nhập kho, xuất kho và hoàn kho. Xuất kho nhiều dòng được thực hiện nguyên tử trong transaction: nếu một dòng không đáp ứng điều kiện thì không để một phần đơn hàng bị trừ kho. `operation_id` giúp phát hiện yêu cầu đã thực hiện và tránh trừ lặp.

Kho sử dụng transaction có khóa ghi phù hợp với SQLite (ví dụ `BEGIN IMMEDIATE` trong service) để tuần tự hóa những cập nhật cạnh tranh. Quy tắc không cho tồn âm được kiểm tra ở tầng nghiệp vụ và củng cố bởi transaction/schema. Hoàn kho kiểm tra phải có xuất kho gốc và tổng lượng hoàn không vượt lượng đã xuất; lịch sử EXPORT ban đầu được giữ nguyên và ghi movement RESTORE mới.

## 5.4. Invoice Service

Invoice Service tạo và lưu hóa đơn theo đơn hàng đã được xác nhận, chống hóa đơn trùng cho cùng order, cung cấp tra cứu và quản lý trạng thái. Hóa đơn bắt đầu chưa thanh toán. Trạng thái vòng đời hóa đơn và trạng thái thanh toán được phân biệt: hóa đơn có thể đang hoạt động nhưng khoản thanh toán vẫn UNPAID; khi giao dịch hợp lệ được xác nhận, trạng thái thanh toán mới là PAID. Hóa đơn có thể bị hủy theo điều kiện nghiệp vụ.

## 5.5. Payment Service

Payment Service tiếp nhận xác nhận giả lập, đối chiếu số tiền kỳ vọng, phương thức, mã giao dịch và trạng thái hóa đơn. Mã `transaction_code` duy nhất; hệ thống xử lý yêu cầu lặp cùng nội dung theo hướng trả lại giao dịch cũ, còn cùng mã với nội dung khác là xung đột. Ràng buộc duy nhất một giao dịch SUCCESS trên hóa đơn là lớp bảo vệ ở database. Chỉ khi Payment xác nhận thành công, Integration Service mới yêu cầu Invoice Service cập nhật trạng thái thanh toán.

Không có tiền thật được chuyển; dữ liệu thanh toán trong demo chỉ chứng minh các bước xác nhận và phối hợp trạng thái.

## 5.6. Integration Service và workflow

Integration Service cung cấp cổng API thống nhất cho frontend. Workflow đặt đơn phối hợp Sales → Inventory → Invoice; workflow thanh toán phối hợp Invoice → Payment → cập nhật Invoice (và trạng thái Order khi cần). Mỗi workflow có correlation/workflow ID, idempotency key, trạng thái và nhật ký bước. Khi một service phụ thuộc không sẵn sàng, Hub dừng luồng và trả lỗi phù hợp, không giả định bước đó thành công.

Các bước phân tán không nằm trong cùng một transaction ACID. Vì vậy, cơ chế compensation/recovery cần đọc trạng thái đã lưu và đối chiếu trạng thái các service trước khi lặp hoặc bù trừ. Đây là điểm quan trọng để tránh hoàn kho hai lần hoặc ghi nhận thanh toán trùng sau timeout.

## 5.7. Frontend

Giao diện được tổ chức thành trang tổng quan, bán hàng, kho, hóa đơn, thanh toán và nhật ký. JavaScript gửi API request đến Integration Service, cập nhật danh sách/biểu mẫu và phản hồi theo status. Khi backend chưa chạy, giao diện cần hiển thị lỗi thay vì thay bằng dữ liệu giả khiến người xem tưởng giao dịch đã hoàn tất. Các màn hình demo có thể dùng để minh họa đặt đơn thành công, hết hàng và sử dụng lại mã giao dịch.

## 5.8. Nhật ký, giám sát và đối soát

Nhật ký tích hợp ghi nhận các bước gọi API, trạng thái, thời gian, correlation ID và kết quả phù hợp. Dữ liệu nhạy cảm được lọc trước khi lưu. Workflow có thể được truy vấn để xác định đang chạy, thành công hay thất bại. Chức năng đối soát so sánh đơn, movement, hóa đơn và thanh toán, đồng thời chỉ ra service nào không khả dụng hoặc có bất nhất.

Log không thay thế dữ liệu nghiệp vụ và không nên lưu thông tin bí mật/nhạy cảm nguyên dạng. Với vận hành thật cần quy định retention, phân quyền xem log và cảnh báo.

## 5.9. Cài đặt và khởi động hệ thống

### Môi trường

Repository hướng dẫn Python 3.11 trở lên, Git và Windows/macOS/Linux. Trên Windows PowerShell, các lệnh tham khảo:

```powershell
git clone https://github.com/datco06/Nhom7-THHT.git
cd Nhom7-THHT
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
Copy-Item .env.example .env
python scripts\init_databases.py
python scripts\seed_data.py
python start.py
```

Trên macOS/Linux:

```bash
git clone https://github.com/datco06/Nhom7-THHT.git
cd Nhom7-THHT
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env
python scripts/init_databases.py
python scripts/seed_data.py
python start.py
```

Tên tham số/cấu hình có thể tùy chỉnh theo phiên bản; cần ưu tiên README và `.env.example` trong repository đang bàn giao. Script `start.py` khởi động các service và frontend, kiểm tra cổng/health theo hướng dẫn của dự án. Nhấn Ctrl+C để dừng tiến trình.

### Địa chỉ truy cập

| Thành phần | Địa chỉ |
|---|---|
| Frontend | `http://127.0.0.1:3000` |
| Integration Service | `http://127.0.0.1:8000` |
| Sales Service | `http://127.0.0.1:8001` |
| Inventory Service | `http://127.0.0.1:8002` |
| Invoice Service | `http://127.0.0.1:8003` |
| Payment Service | `http://127.0.0.1:8004` |
| Swagger UI từng FastAPI service | `http://127.0.0.1:<port>/docs` |

Trong quá trình kiểm thử, có thể kiểm tra `/health` tại từng cổng và readiness endpoint được service cung cấp. Các địa chỉ thực tế lấy từ `.env` nếu đã đổi cổng.

## 5.10. Phân công và phối hợp nhóm

Đề cương ban đầu dự kiến ba vai trò: (1) frontend và Sales; (2) backend, database, Inventory/Invoice/Payment; (3) system integration, API contract, kiểm thử và tài liệu. README repository có thể ghi nhận cơ cấu/vai trò khác theo từng giai đoạn phát triển. Vì vậy báo cáo cuối cần xác nhận phân công thực tế với nhóm; không tự điền tên hoặc tỷ lệ đóng góp khi chưa có xác nhận.

Các nguyên tắc phối hợp: thống nhất API contract và mã lỗi trước tích hợp; phân chia thư mục/nhánh; review thay đổi; tích hợp thường xuyên; cùng chạy lại toàn bộ demo và hiểu được dữ liệu đi qua từng service.

---

# CHƯƠNG 6. KIỂM THỬ, TRÌNH DIỄN VÀ ĐÁNH GIÁ

## 6.1. Mục tiêu và phạm vi kiểm thử

Kiểm thử nhằm xác nhận service khởi động và kết nối dữ liệu; API tuân thủ hợp đồng; quy tắc nghiệp vụ hoạt động; quy trình liên service giữ dữ liệu nhất quán; lỗi và ngoại lệ được trả về có kiểm soát; frontend phản ánh đúng kết quả backend. Phạm vi gồm Integration, Sales, Inventory, Invoice, Payment, giao diện và luồng end-to-end.

## 6.2. Môi trường và phương pháp

Bản kiểm thử được cung cấp mô tả Windows, Python 3.11.9, FastAPI, Visual Studio Code, Postman và localhost; các service theo cổng 8000–8004, frontend cổng 3000. Mã nguồn hiện cũng có Pytest unit/integration/E2E và SQLite database tạm cho kiểm thử tự động. Hai cách kiểm thử bổ trợ nhau:

- **Unit test:** kiểm tra service, repository, transaction và quy tắc cục bộ.
- **Integration/API test:** kiểm tra endpoint, schema, status code và kết nối thành phần.
- **End-to-End:** tạo dữ liệu, đặt đơn, thanh toán, xác nhận trạng thái và log qua gateway.
- **Manual/Postman/UI:** kiểm tra endpoint và thao tác trực quan; ảnh chụp là bằng chứng thực hiện khi được đính kèm.

## 6.3. Kết quả health/readiness

Bản kết quả kiểm thử được cung cấp ghi nhận các trường hợp sau đều trả `200 OK`:

| Mã TC | Nội dung | Kết quả mong đợi | Kết quả ghi nhận |
|---|---|---|---|
| HC01 | Integration Service Health | HTTP 200, dịch vụ hoạt động | 200 OK |
| HC02 | Integration Service Ready | HTTP 200, sẵn sàng | 200 OK |
| HC03 | Sales Service Ready | HTTP 200, sẵn sàng | 200 OK |
| HC04 | Inventory Service Ready | HTTP 200, sẵn sàng | 200 OK |
| HC05 | Invoice Service Ready | HTTP 200, sẵn sàng | 200 OK |
| HC06 | Payment Service Ready | HTTP 200, sẵn sàng | 200 OK |

Kết quả trên phản ánh báo cáo chạy thử được cung cấp. Khi nộp, nên đính kèm ảnh Postman/terminal tương ứng hoặc chạy lại để đảm bảo khớp phiên bản hiện hành.

## 6.4. Kết quả Dashboard

| Mã TC | Nội dung | Kết quả ghi nhận |
|---|---|---|
| DB01 | Lấy dữ liệu tổng quan qua API | HTTP 200, `success: true`, có các trường thống kê |
| DB02 | So sánh số liệu giao diện với API | Báo cáo kiểm thử ghi nhận 8/8 chỉ số khớp dữ liệu API |

Các KPI giúp người xem nắm tổng quan đơn hàng, hàng tồn, hóa đơn và doanh thu theo số liệu API. Cần ghi chú dữ liệu là dữ liệu mẫu và ảnh chụp dashboard được đặt ở phụ lục khi hoàn tất.

## 6.5. Ma trận kiểm thử chức năng/nghiệp vụ

| Mã TC | Kịch bản | Kết quả mong đợi | Kết quả ghi nhận |
|---|---|---|---|
| KH01 | Lấy danh sách khách hàng | Trả danh sách hợp lệ | Đạt theo báo cáo kiểm thử |
| KH02 | Tạo khách hàng hợp lệ | Tạo thành công | Đạt theo báo cáo kiểm thử |
| KH03 | Tạo khách hàng thiếu trường bắt buộc | Từ chối, thông báo validation | Đạt theo báo cáo kiểm thử |
| KH04 | Tạo khách hàng trùng mã | Không tạo dữ liệu trùng | Đạt theo báo cáo kiểm thử |
| KHO01 | Lấy danh sách sản phẩm | Trả danh sách hợp lệ | Đạt theo báo cáo kiểm thử |
| KHO02 | Kiểm tra tồn kho | Trả số lượng hiện có chính xác | Đạt theo báo cáo kiểm thử |
| DH01 | Lấy danh sách đơn | Trả danh sách đơn hàng | Đạt theo báo cáo kiểm thử |
| DH02 | Tạo đơn hợp lệ | Đơn được tạo; workflow tiếp tục theo quy tắc | Đạt theo báo cáo kiểm thử |
| HD01 | Lấy danh sách hóa đơn | Trả danh sách hóa đơn | Đạt theo báo cáo kiểm thử |
| HD02 | Tra hóa đơn sau khi tạo đơn | Có hóa đơn theo quy trình | Đạt theo báo cáo kiểm thử |
| HD03 | Đối chiếu tổng tiền | Hóa đơn khớp tổng tiền đơn | Đạt theo báo cáo kiểm thử |
| HD04 | Trạng thái hóa đơn sau thanh toán | Trạng thái thanh toán cập nhật đúng | Đạt theo báo cáo kiểm thử |
| TT01 | Thanh toán hóa đơn hợp lệ | Giao dịch thành công | Đạt theo báo cáo kiểm thử |
| TT02 | Kiểm tra sau thanh toán | Payment và hóa đơn đồng bộ | Đạt theo báo cáo kiểm thử |

`docs/backend_acceptance_checklist.md` trong repository đánh dấu PASS cho các phần Sales, Inventory, Invoice, Payment, Integration, database, logging/reconciliation và kiểm thử tổng thể. Bảng này bổ trợ các bằng chứng Pytest có trong source.

## 6.6. Kiểm thử ngoại lệ

### 6.6.1. Đặt vượt tồn kho

Báo cáo chạy thử cung cấp mô tả yêu cầu đặt 60 sản phẩm SP001 khi tồn thực tế 57. Kết quả thực tế được ghi nhận là HTTP 400 `INSUFFICIENT_STOCK`, thời gian phản hồi 44 ms; thông báo nêu số lượng yêu cầu và số lượng hiện có. Điều này thể hiện hệ thống từ chối yêu cầu không đáp ứng tồn kho. Sau khi chạy lại, cần kiểm tra thêm tồn kho không đổi, không có movement EXPORT và không tạo hóa đơn; các test Inventory trong repository cũng bao gồm kiểm tra xuất kho nguyên tử/thiếu hàng.

### 6.6.2. Thanh toán sai số tiền

Dữ liệu được ghi trong báo cáo thử: hóa đơn `INV-6D905DAC`, tổng 500.000 VNĐ, yêu cầu thanh toán 400.000 VNĐ, phương thức chuyển khoản. Kết quả: HTTP 400 `PAYMENT_AMOUNT_MISMATCH`, thời gian phản hồi 30 ms, nội dung phản hồi nêu số tiền nhận và số tiền kỳ vọng. Hệ thống từ chối xác nhận giao dịch. Cần xác minh trạng thái hóa đơn vẫn UNPAID và không tồn tại Payment SUCCESS tương ứng; quy tắc này cũng được kiểm thử tự động ở workflow/service.

### 6.6.3. Inventory Service ngừng hoạt động

Báo cáo chạy thử mô tả dừng Inventory Service nhưng giữ Integration Service hoạt động, sau đó gửi đơn KH001 mua 2 SP001. Kết quả: HTTP 503 `SERVICE_UNAVAILABLE`, thời gian phản hồi ghi nhận 2,11 giây, nội dung chỉ ra `inventory_service` không khả dụng. Đây là kết quả phù hợp mong đợi: Hub vẫn tiếp nhận yêu cầu nhưng dừng workflow, không tiếp tục giả định đã xuất kho. Cần đối chiếu không có hóa đơn mới/không trừ kho để khẳng định tính toàn vẹn và chạy lại sau khi khởi động Inventory để kiểm tra phục hồi.

## 6.7. Kiểm thử tự động và kết quả nghiệm thu repository

Bảng nghiệm thu backend ghi nhận:

- Kiến trúc Hub & Spoke, năm dịch vụ, năm SQLite DB riêng: PASS.
- Kiểm tra integrity của database (`integrity_check`, `foreign_key_check`): PASS theo checklist.
- Sales, Inventory, Invoice, Payment: PASS theo test unit/API/E2E liên quan.
- Integration workflow, idempotency, compensation/recovery: PASS theo checklist.
- Nhật ký, lọc dữ liệu nhạy cảm và đối soát: PASS theo checklist.
- Chạy toàn bộ test: **101 passed** theo lệnh được ghi trong checklist (`pytest tests/ -q` trong môi trường dự án).

Con số 101 là kết quả ghi nhận trong tài liệu repository, không phải số lần chạy mới của báo cáo này. Trước khi nộp nên chạy lại lệnh trong đúng môi trường, ghi thời gian/commit và lưu nguyên văn output để có bằng chứng hiện thời.

Các bài test E2E trong repository mô phỏng các app FastAPI bằng HTTPX ASGITransport và database SQLite tạm: tạo khách hàng/sản phẩm qua gateway, đặt đơn với `Idempotency-Key`, thanh toán đúng tiền, kiểm tra trạng thái đơn và log tích hợp. Bộ test Inventory có kịch bản ngăn overselling, operation ID trùng, hoàn kho và đồng thời; Payment có kiểm tra trùng mã và chống nhiều thanh toán SUCCESS cùng hóa đơn.

## 6.8. Kịch bản trình diễn đề xuất

1. Khởi tạo database và dữ liệu mẫu; chạy `start.py`.
2. Mở giao diện tại `http://127.0.0.1:3000`; xác nhận Dashboard và trạng thái service.
3. Tạo hoặc chọn khách hàng và sản phẩm; ghi lại lượng tồn trước giao dịch.
4. Tạo đơn hàng hợp lệ; trình bày mã đơn, tổng tiền, lượng tồn sau xuất, hóa đơn UNPAID.
5. Thử tạo đơn vượt tồn; trình bày lỗi, sau đó tra cứu để chứng minh không tạo trạng thái thành công.
6. Thanh toán đúng số tiền với mã giao dịch mới; xác nhận payment được ghi và trạng thái thanh toán hóa đơn đổi PAID.
7. Thử thanh toán sai số tiền hoặc gửi trùng mã giao dịch; chứng minh request bị từ chối/được xử lý idempotent, không ghi nhận doanh thu lần hai.
8. Mở nhật ký tích hợp/workflow để truy vết các bước.
9. Nếu demo lỗi service, dừng Inventory, tạo yêu cầu, kiểm tra 503, khởi động lại và đối chiếu dữ liệu.

Không nên dùng cùng một mã giao dịch trong lần trình diễn lại nếu muốn tạo giao dịch mới; sử dụng dữ liệu/ID mới hoặc khởi tạo lại DB theo hướng dẫn.

## 6.9. Bằng chứng cần đính kèm

- Hình 6.1: Dashboard và số liệu API.
- Hình 6.2: Health/readiness của các dịch vụ.
- Hình 6.3: Đơn hợp lệ, chi tiết đơn và tồn kho trước/sau.
- Hình 6.4: Hóa đơn UNPAID trước xác nhận và PAID sau xác nhận.
- Hình 6.5: Lỗi vượt tồn và mã lỗi.
- Hình 6.6: Lỗi thanh toán sai tiền, chứng minh hóa đơn vẫn chưa thanh toán.
- Hình 6.7: Inventory Service ngừng hoạt động và phản hồi 503.
- Hình 6.8: Nhật ký workflow và kết quả Pytest.

Các placeholder hình trong báo cáo này cần được thay bằng ảnh thực tế, có chú thích mã test, thời điểm chụp và dữ liệu liên quan. Không coi hình minh họa wireframe hoặc ảnh dự kiến là bằng chứng kiểm thử đã thực hiện.

## 6.10. Đánh giá

### Ưu điểm

- Thể hiện quy trình liên phân hệ có dữ liệu xuyên suốt, không chỉ là các CRUD độc lập.
- Tách service và database giúp rõ trách nhiệm, độc lập kiểm thử và thể hiện mô hình tích hợp.
- Có validation, mã lỗi, transaction, unique constraints và idempotency cho các thao tác quan trọng.
- Có xử lý các tình huống thiếu kho, sai số tiền, service không khả dụng; có log và hướng đối soát.
- Có hướng dẫn chạy local, script khởi động, API docs và bộ test tự động.

### Hạn chế và rủi ro

- SQLite và triển khai localhost phù hợp demo nhưng hạn chế khả năng mở rộng ghi đồng thời và vận hành nhiều node.
- Giao tiếp đồng bộ khiến workflow chịu ảnh hưởng của timeout/độ trễ service; kết quả không rõ phải đối soát trước retry.
- Chưa tích hợp cổng thanh toán/ngân hàng thật; trạng thái SUCCESS chỉ là mô phỏng xác nhận.
- Cần rà soát đồng nhất tài liệu: một số tài liệu khởi tạo/thiết kế ban đầu mô tả trạng thái PLANNED, cơ cấu nhóm và API có thể khác phiên bản hiện tại. Báo cáo cuối lấy mã nguồn, README, backend handover và kết quả chạy phiên bản nộp làm căn cứ.
- Kết quả thủ công trong bản ghi kiểm thử không thay thế bằng chứng chạy lại cùng commit; cần bổ sung ảnh và log phù hợp.
- Chưa đủ cơ sở để kết luận về bảo mật, hiệu năng tải lớn, backup/khôi phục sản xuất hoặc tuân thủ hóa đơn điện tử.

---

# CHƯƠNG 7. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 7.1. Kết luận

MiniERP đã xây dựng được mô hình tích hợp các chức năng bán hàng, kho, hóa đơn và thanh toán thông qua REST API. Hệ thống thể hiện kiến trúc ba tầng, Hub & Spoke, Database per Service và vai trò điều phối của Integration Service. Quy trình đặt hàng nối dữ liệu từ khách hàng và đơn hàng tới tồn kho và hóa đơn; quy trình thanh toán xác nhận giao dịch rồi mới cập nhật trạng thái thanh toán.

Các quy tắc cốt lõi được đưa vào thiết kế và kiểm thử: số lượng hợp lệ, không bán vượt tồn, không lập hóa đơn trước điều kiện nghiệp vụ, hóa đơn ban đầu chưa thanh toán, tiền xác nhận phải khớp, mã giao dịch không được xử lý lặp và các lỗi liên dịch vụ phải được phản hồi có kiểm soát. Repository ghi nhận 101 bài kiểm thử Pytest đạt và các hạng mục nghiệm thu backend PASS; báo cáo thử nghiệm được cung cấp ghi nhận health checks, Dashboard, chức năng khách hàng/kho/đơn/hóa đơn/thanh toán cùng một số tình huống ngoại lệ đạt kết quả mong đợi.

Đề tài đạt mục tiêu học tập về kết nối, điều phối và duy trì tính nhất quán ở phạm vi mô phỏng. MiniERP không phải phần mềm kế toán/ERP đầy đủ và không nên triển khai công khai như hệ thống sản xuất nếu chưa bổ sung bảo mật, quản trị vận hành và quy trình nghiệp vụ thực tế.

## 7.2. Kinh nghiệm thu được

- API contract cần được thống nhất sớm; thay đổi endpoint hoặc trạng thái muộn gây lỗi phối hợp.
- Mỗi service cần sở hữu dữ liệu và quy tắc của mình; không nên để frontend tự tính hoặc cập nhật trạng thái nghiệp vụ.
- Giao dịch phân tán không thể xử lý như một transaction SQL duy nhất; workflow phải có trạng thái, idempotency, log, đối soát và bù trừ cẩn trọng.
- Timeout không đồng nghĩa thao tác thất bại; cần tra cứu trước khi retry hoặc hoàn kho.
- Kiểm thử cần bao gồm cả tính toàn vẹn sau lỗi, không chỉ xác nhận mã HTTP trả về.
- Tài liệu, dữ liệu mẫu và hướng dẫn chạy lại là một phần của sản phẩm tích hợp.

## 7.3. Hướng phát triển

1. **Bảo mật:** bổ sung xác thực, phân quyền vai trò, quản lý bí mật, HTTPS, CORS chặt chẽ, audit access và bảo vệ dữ liệu cá nhân.
2. **Cơ sở dữ liệu:** chuyển sang PostgreSQL khi cần nhiều người dùng/ghi đồng thời; bổ sung migration, backup và khôi phục định kỳ.
3. **Tích hợp bất đồng bộ:** dùng message broker/event-driven architecture cho các bước không cần phản hồi tức thời; thiết kế retry, dead-letter và outbox.
4. **Workflow bền vững:** lưu trạng thái Saga đầy đủ, timeout chính sách rõ ràng, idempotency key có thời hạn/quy tắc, recovery worker và cảnh báo workflow treo.
5. **Đối soát nâng cao:** dashboard sai lệch giữa đơn–kho–hóa đơn–thanh toán và công cụ xử lý thủ công có audit.
6. **Nghiệp vụ:** bổ sung trả hàng/hoàn tiền, nhiều kho, chiết khấu/thuế, đơn nhiều sản phẩm, kiểm kê và quản lý công nợ chi tiết.
7. **Kiểm thử:** mở rộng contract test, kiểm thử trình duyệt tự động, kiểm thử tải, chaos/fault injection và coverage; chạy CI trên pull request.
8. **Triển khai:** đóng gói Docker Compose, cấu hình môi trường tách biệt, giám sát/metrics/tracing và quy trình release.
9. **Tài liệu:** đồng bộ README, API contract, database schema, báo cáo, ảnh bằng chứng và kết quả test theo cùng một commit.

---

# TÀI LIỆU THAM KHẢO VÀ PHỤ LỤC

## Tài liệu tham khảo

1. Repository dự án MiniERP: [https://github.com/datco06/Nhom7-THHT](https://github.com/datco06/Nhom7-THHT).
2. `README.md` – tổng quan, công nghệ, cấu trúc và hướng dẫn khởi động.
3. `docs/backend_handover.md` – kiến trúc backend, cổng service và danh mục public API bàn giao.
4. `docs/api_contract.md`, `docs/internal_api_contract.md` – hợp đồng API và quy ước phản hồi.
5. `docs/database_design.md`, `docs/data_dictionary.md` – thiết kế dữ liệu và từ điển dữ liệu.
6. `docs/business_workflow.md`, `docs/status_transitions.md` – quy trình và trạng thái nghiệp vụ.
7. `docs/error_codes.md`, `docs/backend_acceptance_checklist.md` – mã lỗi và nghiệm thu.
8. Các test trong `tests/unit/`, `tests/integration/`, `tests/end_to_end/`.
9. Bản ghi kết quả kiểm thử hệ thống được nhóm cung cấp kèm đề bài/báo cáo.

## Phụ lục A. API request minh họa

Ví dụ dữ liệu xác nhận thanh toán giả lập (mã và giá trị cần lấy từ hóa đơn thực tế trong môi trường demo):

```json
{
  "invoice_id": "INV001",
  "transaction_code": "TXN-DEMO-001",
  "amount": 750000,
  "payment_method": "BANK_TRANSFER"
}
```

Yêu cầu được gửi tới `POST /api/payments/confirm` qua Integration Service, kèm `Idempotency-Key` theo hợp đồng API. Không sử dụng ví dụ này để khẳng định giao dịch thật đã được thanh toán.

## Phụ lục B. Danh mục kịch bản kiểm thử đề xuất

| Mã | Kịch bản | Tiêu chí đạt |
|---|---|---|
| TC01 | Mua 3 khi tồn 50 | Đơn thành công, kho còn 47, hóa đơn UNPAID |
| TC02 | Mua 60 khi tồn 50 | Từ chối, kho không đổi, không có hóa đơn |
| TC03 | Số lượng 0/âm/không nguyên | Validation từ chối |
| TC04 | Sản phẩm không tồn tại/ngừng hoạt động | Từ chối với mã lỗi phù hợp |
| TC05 | Đơn thành công | Chỉ một hóa đơn, tổng khớp đơn, UNPAID |
| TC06 | Thanh toán đúng tiền | Có Payment SUCCESS và payment status PAID |
| TC07 | Thanh toán sai tiền | Từ chối, không có xác nhận thành công, hóa đơn vẫn UNPAID |
| TC08 | Gửi lại mã giao dịch | Không ghi nhận giao dịch/doanh thu lần hai |
| TC09 | Inventory Service dừng | Trả lỗi dịch vụ, không lập hóa đơn |
| TC10 | Invoice Service lỗi sau xuất kho | Có log/workflow, đối soát và bù trừ nếu phù hợp |
| TC11 | Hai yêu cầu đồng thời vượt tổng tồn | Tối đa lượng tồn được xuất, không âm kho |

## Phụ lục C. Danh mục hình cần chèn

1. Sơ đồ các phân hệ nghiệp vụ và dữ liệu trao đổi.
2. Sơ đồ quy trình đặt hàng/thanh toán, gồm nhánh thiếu hàng và nhánh lỗi dịch vụ.
3. Sơ đồ kiến trúc Three-Tier/Hub & Spoke.
4. Sơ đồ triển khai các service và database.
5. ERD quan hệ logic.
6. Wireframe hoặc ảnh Dashboard thực tế.
7. Ảnh kiểm thử API và giao diện tương ứng từng nhóm test.

**Kết thúc báo cáo.**
