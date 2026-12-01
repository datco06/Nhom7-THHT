(function () {
    "use strict";

    const API_BASE = "http://127.0.0.1:8000";
    const PAGE_SIZE = 20;
    const state = {
        customers: [],
        products: [],
        invoices: [],
        orders: { page: 1, totalPages: 0 },
        productsPage: { page: 1, totalPages: 0 },
        movements: { page: 1, totalPages: 0 },
        invoicesPage: { page: 1, totalPages: 0 },
        payments: { page: 1, totalPages: 0 },
        logs: { page: 1, totalPages: 0 },
        workflows: { page: 1, totalPages: 0 }
    };

    class ApiError extends Error {
        constructor(message, code, details, status) {
            super(message);
            this.name = "ApiError";
            this.code = code || "UNKNOWN_ERROR";
            this.details = details || null;
            this.status = status || 0;
        }
    }

    function qs(selector, root) {
        return (root || document).querySelector(selector);
    }

    function qsa(selector, root) {
        return Array.from((root || document).querySelectorAll(selector));
    }

    function escapeHtml(value) {
        return String(value == null ? "" : value).replace(/[&<>"']/g, function (char) {
            return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char];
        });
    }

    function money(value) {
        const amount = Number(value);
        return Number.isFinite(amount) ? new Intl.NumberFormat("vi-VN").format(amount) + " ₫" : "—";
    }

    function dateTime(value) {
        if (!value) return "—";
        const date = new Date(value);
        if (Number.isNaN(date.getTime())) return escapeHtml(value);
        return new Intl.DateTimeFormat("vi-VN", {
            day: "2-digit", month: "2-digit", year: "numeric",
            hour: "2-digit", minute: "2-digit"
        }).format(date);
    }

    function unwrapList(data) {
        if (Array.isArray(data)) return { items: data, pagination: null };
        if (data && Array.isArray(data.items)) return { items: data.items, pagination: data.pagination || null };
        return { items: [], pagination: null };
    }

    async function request(path, options) {
        const config = options || {};
        const headers = Object.assign({
            Accept: "application/json",
            "X-Correlation-ID": "FRONT-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 8)
        }, config.headers || {});
        if (config.body != null && !headers["Content-Type"]) headers["Content-Type"] = "application/json";
        const controller = new AbortController();
        const timeout = window.setTimeout(function () { controller.abort(); }, 15000);
        let response;
        let rawBody = "";
        try {
            response = await fetch(API_BASE + path, Object.assign({}, config, { headers: headers, signal: controller.signal }));
            rawBody = await response.text();
        } catch (error) {
            if (error && error.name === "AbortError") {
                throw new ApiError("Integration Service không phản hồi trong 15 giây.", "SERVICE_TIMEOUT", null, 0);
            }
            throw new ApiError("Không thể kết nối Integration Service tại " + API_BASE + ".", "SERVICE_UNAVAILABLE", null, 0);
        } finally {
            window.clearTimeout(timeout);
        }

        let result = null;
        if (rawBody) {
            try {
                result = JSON.parse(rawBody);
            } catch (error) {
                throw new ApiError("Máy chủ trả về nội dung không phải JSON (HTTP " + response.status + ").", "INVALID_RESPONSE", null, response.status);
            }
        }

        if (!response.ok || !result || result.success === false) {
            const error = result && result.error ? result.error : {};
            const message = result && result.message ? result.message : "Yêu cầu thất bại với HTTP " + response.status + ".";
            throw new ApiError(message, error.code, error.details, response.status);
        }
        return result.data;
    }

    function notify(title, message, isError, code) {
        let region = qs(".toast-region");
        if (!region) {
            region = document.createElement("div");
            region.className = "toast-region";
            region.setAttribute("aria-live", "polite");
            document.body.appendChild(region);
        }
        const toast = document.createElement("div");
        toast.className = "toast" + (isError ? " error" : "");
        toast.innerHTML = "<strong>" + escapeHtml(title) + "</strong>" + escapeHtml(message || "");
        if (code) toast.innerHTML += '<small>' + escapeHtml(code) + "</small>";
        region.appendChild(toast);
        window.setTimeout(function () {
            toast.remove();
            if (!region.children.length) region.remove();
        }, 6000);
    }

    function setFeedback(element, message, error, code, details) {
        if (!element) return;
        if (!message) {
            element.className = "form-feedback";
            element.textContent = "";
            return;
        }
        element.className = "form-feedback visible" + (error ? "" : " success");
        element.innerHTML = escapeHtml(message);
        if (code) element.innerHTML += '<span class="error-code">' + escapeHtml(code) + "</span>";
        if (details) element.innerHTML += "<br>" + escapeHtml(JSON.stringify(details));
    }

    function statusBadge(status) {
        const value = String(status || "UNKNOWN").toUpperCase();
        const kind = {
            SUCCESS: "success", COMPLETED: "completed", PAID: "paid", RUNNING: "running",
            PENDING: "pending", PROCESSING: "pending", CONFIRMED: "confirmed", UNPAID: "unpaid", COMPENSATING: "compensating",
            FAILED: "failed", REJECTED: "failed", CANCELLED: "cancelled", TIMEOUT: "timeout", COMPENSATED: "compensated"
        }[value] || "pending";
        return '<span class="status-badge status-' + kind + '">' + escapeHtml(value) + "</span>";
    }

    function renderPagination(name, pagination, onPage) {
        const container = qs('[data-pagination="' + name + '"]');
        if (!container) return;
        const page = pagination && pagination.page ? pagination.page : 1;
        const totalPages = pagination && pagination.total_pages ? pagination.total_pages : 0;
        const totalItems = pagination && pagination.total_items ? pagination.total_items : 0;
        if (!totalPages) {
            container.innerHTML = totalItems ? '<span>' + totalItems + " bản ghi</span>" : "";
            return;
        }
        container.innerHTML =
            "<span>Trang " + page + " / " + totalPages + " · " + totalItems + " bản ghi</span>" +
            '<div class="pagination-actions"><button class="button button-quiet" data-page-step="-1"' + (page <= 1 ? " disabled" : "") + ">← Trước</button>" +
            '<button class="button button-quiet" data-page-step="1"' + (page >= totalPages ? " disabled" : "") + ">Sau →</button></div>";
        qsa("[data-page-step]", container).forEach(function (button) {
            button.addEventListener("click", function () { onPage(page + Number(button.dataset.pageStep)); });
        });
    }

    function setTableState(selector, message, colspan) {
        const target = qs(selector);
        if (target) target.innerHTML = '<tr><td class="table-state" colspan="' + colspan + '">' + escapeHtml(message) + "</td></tr>";
    }

    function showDialog(title, content) {
        const dialog = qs("[data-detail-dialog]");
        if (!dialog) return;
        const heading = qs("[data-dialog-title]", dialog);
        const body = qs("[data-dialog-content]", dialog);
        if (heading) heading.textContent = title;
        if (body) body.innerHTML = content;
        if (!dialog.open) dialog.showModal();
    }

    function prettyJson(value) {
        if (value == null || value === "") return "Không có dữ liệu";
        let parsed = value;
        if (typeof value === "string") {
            try { parsed = JSON.parse(value); } catch (error) { parsed = value; }
        }
        if (typeof parsed === "string") return parsed;
        return JSON.stringify(parsed, null, 2);
    }

    function detailItem(label, value) {
        return '<div class="detail-item"><small>' + escapeHtml(label) + "</small><strong>" + escapeHtml(value == null || value === "" ? "—" : value) + "</strong></div>";
    }

    function tableError(error) {
        console.error("[MiniERP API]", error);
        notify("Không thể tải dữ liệu", error.message, true, error.code);
    }

    async function loadHome() {
        const servicesTarget = qs("[data-home-services]");
        const connection = qs("[data-home-connection]");
        const indicator = connection && connection.parentElement;
        const renderServices = function (services) {
            if (!servicesTarget) return;
            servicesTarget.innerHTML = services.map(function (service) {
                const status = String(service.status || "unknown").toLowerCase();
                return '<div class="service-card"><div class="service-card-top"><i class="service-dot ' + escapeHtml(status) + '"></i><span>' +
                    escapeHtml(service.service) + '</span></div><div class="service-card-meta"><span>:' + escapeHtml(service.port) +
                    "</span><span>" + escapeHtml(service.response_time_ms == null ? "— ms" : service.response_time_ms + " ms") + "</span></div></div>";
            }).join("");
        };
        try {
            const data = await request("/api/dashboard/services-status");
            const services = data && Array.isArray(data.services) ? data.services : [];
            renderServices(services);
            const degraded = services.length !== 5 || services.some(function (item) { return item.status !== "running"; });
            if (connection) connection.textContent = degraded ? "Có dịch vụ cần kiểm tra" : "Gateway đang hoạt động";
            if (indicator) indicator.classList.toggle("offline", degraded);
        } catch (error) {
            if (servicesTarget) servicesTarget.innerHTML = '<div class="loading-card">Không tải được trạng thái dịch vụ. Kiểm tra Integration Service và thử lại.</div>';
            if (connection) connection.textContent = "Không kết nối được gateway";
            if (indicator) indicator.classList.add("offline");
            tableError(error);
        }
    }

    async function loadDashboard() {
        const kpis = qs("[data-dashboard-kpis]");
        const ordersTarget = qs("[data-dashboard-orders]");
        const servicesTarget = qs("[data-dashboard-services]");
        const updated = qs("[data-dashboard-updated]");
        const connection = qs("[data-dashboard-connection]");
        const tasks = await Promise.allSettled([
            request("/api/dashboard/summary"),
            request("/api/dashboard/recent-orders?limit=5"),
            request("/api/dashboard/services-status")
        ]);
        if (tasks[0].status === "fulfilled") {
            const data = tasks[0].value || {};
            const cards = [
                ["Tổng đơn hàng", data.total_orders, "▧", "icon-blue", "Đơn hàng được ghi nhận"],
                ["Đơn hoàn tất", data.completed_orders, "✓", "icon-green", "Trạng thái COMPLETED"],
                ["Hóa đơn chưa trả", data.unpaid_invoices, "◷", "icon-amber", "Đang chờ thanh toán"],
                ["Hóa đơn đã trả", data.paid_invoices, "▣", "icon-cyan", "Đã xác nhận thanh toán"],
                ["Doanh thu thực thu", money(data.total_revenue), "₫", "icon-green", "Từ giao dịch thành công"],
                ["Tổng sản phẩm", data.total_products, "▤", "icon-violet", "Sản phẩm đang kinh doanh"],
                ["Tổng tồn kho", data.total_stock_quantity, "□", "icon-blue", "Đơn vị sản phẩm"],
                ["Sắp hết hàng", data.low_stock_products, "!", "icon-amber", "Tồn kho ≤ 5"]
            ];
            if (kpis) kpis.innerHTML = cards.map(function (item) {
                return '<article class="kpi-card"><div class="kpi-card-top"><span>' + item[0] + '</span><i class="kpi-icon ' + item[3] + '">' +
                    item[2] + '</i></div><div class="kpi-value">' + (typeof item[1] === "string" ? escapeHtml(item[1]) : new Intl.NumberFormat("vi-VN").format(Number(item[1] || 0))) +
                    '</div><div class="kpi-caption">' + item[4] + "</div></article>";
            }).join("");
        } else {
            if (kpis) kpis.innerHTML = '<div class="loading-card">Không thể tải chỉ số tổng quan.</div>';
            tableError(tasks[0].reason);
        }
        if (tasks[1].status === "fulfilled") {
            const rows = unwrapList(tasks[1].value).items;
            if (ordersTarget) {
                ordersTarget.innerHTML = rows.length ? rows.map(function (order) {
                    return "<tr><td><strong>" + escapeHtml(order.order_id) + "</strong></td><td>" + escapeHtml(order.customer_name || order.customer_id) +
                        '</td><td>' + money(order.total_amount) + "</td><td>" + statusBadge(order.status) + "</td><td>" + dateTime(order.created_at) + "</td></tr>";
                }).join("") : '<tr><td colspan="5" class="table-state">Chưa có đơn hàng.</td></tr>';
            }
        } else {
            setTableState("[data-dashboard-orders]", "Không thể tải đơn hàng gần đây.", 5);
            tableError(tasks[1].reason);
        }
        if (tasks[2].status === "fulfilled") {
            const services = tasks[2].value && tasks[2].value.services ? tasks[2].value.services : [];
            if (servicesTarget) servicesTarget.innerHTML = services.map(function (service) {
                const status = String(service.status || "unknown").toLowerCase();
                return '<div class="service-row"><i class="service-dot ' + escapeHtml(status) + '"></i><div class="service-row-copy"><strong>' +
                    escapeHtml(service.service) + '</strong><small>:' + escapeHtml(service.port) + " · DB " + escapeHtml(service.database || "unknown") +
                    '</small></div><span class="service-state">' + escapeHtml(service.response_time_ms == null ? "—" : service.response_time_ms + " ms") + "</span></div>";
            }).join("") || '<div class="table-state">Không có dữ liệu dịch vụ.</div>';
        } else {
            if (servicesTarget) servicesTarget.innerHTML = '<div class="table-state">Không thể tải trạng thái dịch vụ.</div>';
            tableError(tasks[2].reason);
        }
        if (updated) updated.textContent = "Cập nhật " + new Intl.DateTimeFormat("vi-VN", { hour: "2-digit", minute: "2-digit" }).format(new Date());
        if (connection) {
            const serviceData = tasks[2].status === "fulfilled" ? tasks[2].value : null;
            const healthy = tasks.every(function (task) { return task.status === "fulfilled"; }) &&
                serviceData && Array.isArray(serviceData.services) && serviceData.services.length === 5 &&
                serviceData.services.every(function (service) { return service.status === "running"; });
            connection.textContent = healthy ? "Live data" : "Cần kiểm tra";
            connection.parentElement.classList.toggle("offline", !healthy);
        }
    }

    async function loadCustomers(includeInactive) {
        const statusFilter = includeInactive ? "" : "&is_active=1";
        const data = await request("/api/customers?page=1&page_size=100" + statusFilter);
        state.customers = unwrapList(data).items;
        const select = qs("#order-customer");
        if (select) {
            select.innerHTML = '<option value="">Chọn khách hàng</option>' + state.customers.map(function (customer) {
                return '<option value="' + escapeHtml(customer.customer_id) + '">' + escapeHtml(customer.name) + " · " + escapeHtml(customer.customer_id) + "</option>";
            }).join("");
            if (!state.customers.length) select.innerHTML = '<option value="">Chưa có khách hàng hoạt động</option>';
        }
    }

    async function loadProductsForForms() {
        const data = await request("/api/products?page=1&page_size=100&is_active=1");
        state.products = unwrapList(data).items;
        qsa(".order-product").forEach(function (select) {
            const current = select.value;
            select.innerHTML = productOptions(current);
        });
        const importSelect = qs("#import-product");
        if (importSelect) {
            importSelect.innerHTML = state.products.map(function (product) {
                return '<option value="' + escapeHtml(product.product_id) + '">' + escapeHtml(product.name) + " · " + escapeHtml(product.product_id) + " · tồn " + escapeHtml(product.stock_quantity) + "</option>";
            }).join("");
        }
        updateOrderTotal();
    }

    function productOptions(selected) {
        return '<option value="">Chọn sản phẩm</option>' + state.products.map(function (product) {
            return '<option value="' + escapeHtml(product.product_id) + '"' + (selected === product.product_id ? " selected" : "") + ">" +
                escapeHtml(product.name) + " · " + money(product.price) + " · tồn " + escapeHtml(product.stock_quantity) + "</option>";
        }).join("");
    }

    function addOrderLine(productId, quantity) {
        const container = qs("[data-order-lines]");
        if (!container) return;
        const row = document.createElement("div");
        row.className = "order-line";
        row.innerHTML = '<select class="order-product" aria-label="Sản phẩm" required>' + productOptions(productId || "") +
            '</select><input class="order-quantity" type="number" min="1" step="1" value="' + escapeHtml(quantity || 1) + '" aria-label="Số lượng" required>' +
            '<button type="button" class="remove-line" aria-label="Xóa sản phẩm">×</button><span class="order-line-total"></span>';
        container.appendChild(row);
        qs(".order-product", row).addEventListener("change", updateOrderTotal);
        qs(".order-quantity", row).addEventListener("input", updateOrderTotal);
        qs(".remove-line", row).addEventListener("click", function () {
            if (container.children.length > 1) row.remove();
            updateOrderTotal();
        });
        updateOrderTotal();
    }

    function updateOrderTotal() {
        const container = qs("[data-order-lines]");
        if (!container) return;
        let total = 0;
        qsa(".order-line", container).forEach(function (row) {
            const product = state.products.find(function (item) { return item.product_id === qs(".order-product", row).value; });
            const quantity = Number(qs(".order-quantity", row).value);
            const subtotal = product && Number.isFinite(quantity) && quantity > 0 ? product.price * quantity : 0;
            total += subtotal;
            const lineTotal = qs(".order-line-total", row);
            if (lineTotal) lineTotal.textContent = product ? money(subtotal) : "";
        });
        const totalElement = qs("[data-order-total]");
        if (totalElement) totalElement.textContent = money(total);
    }

    function renderOrderRows(items) {
        const target = qs("[data-orders-table]");
        const customerNames = new Map(state.customers.map(function (customer) { return [customer.customer_id, customer.name]; }));
        const search = (qs("[data-orders-search]") || {}).value || "";
        const rows = items.filter(function (order) {
            const customer = customerNames.get(order.customer_id) || (order.customer && order.customer.name) || "";
            return !search || [order.order_id, order.customer_id, customer].some(function (value) { return String(value).toLowerCase().includes(search.toLowerCase()); });
        });
        if (target) target.innerHTML = rows.length ? rows.map(function (order) {
            const customer = customerNames.get(order.customer_id) || (order.customer && order.customer.name) || order.customer_id;
            return "<tr><td><span class=\"table-primary\">" + escapeHtml(order.order_id) + '</span><span class="table-secondary">' + escapeHtml(order.customer_id) +
                "</span></td><td>" + escapeHtml(customer) + "</td><td>" + dateTime(order.created_at) + "</td><td>" + money(order.total_amount) +
                "</td><td>" + statusBadge(order.status) + '</td><td><button class="table-action" data-view-order="' + escapeHtml(order.order_id) + '">Chi tiết</button></td></tr>';
        }).join("") : '<tr><td colspan="6" class="table-state">Không tìm thấy đơn hàng phù hợp.</td></tr>';
        qsa("[data-view-order]").forEach(function (button) {
            button.addEventListener("click", function () { viewOrder(button.dataset.viewOrder); });
        });
    }

    async function loadOrders(page) {
        state.orders.page = page || state.orders.page || 1;
        const target = qs("[data-orders-table]");
        if (target) setTableState("[data-orders-table]", "Đang tải đơn hàng…", 6);
        const params = new URLSearchParams({ page: String(state.orders.page), page_size: String(PAGE_SIZE) });
        const filter = (qs("[data-orders-status]") || {}).value;
        const search = ((qs("[data-orders-search]") || {}).value || "").trim();
        if (filter) params.set("status", filter);
        if (/^ORD[\w-]*$/i.test(search)) params.set("order_id", search);
        else if (/^KH[\w-]*$/i.test(search)) params.set("customer_id", search);
        try {
            const data = await request("/api/orders?" + params.toString());
            const result = unwrapList(data);
            renderOrderRows(result.items);
            if (result.pagination) {
                state.orders.totalPages = result.pagination.total_pages || 0;
                const count = qs("[data-orders-count]");
                if (count) count.textContent = result.pagination.total_items + " đơn hàng";
                renderPagination("orders", result.pagination, loadOrders);
            }
        } catch (error) {
            setTableState("[data-orders-table]", "Không thể tải đơn hàng. Kiểm tra API và thử lại.", 6);
            tableError(error);
        }
    }

    async function viewOrder(orderId) {
        try {
            const order = await request("/api/orders/" + encodeURIComponent(orderId));
            const items = Array.isArray(order.items) ? order.items : [];
            const html = '<div class="detail-grid">' + detailItem("Mã đơn", order.order_id) + detailItem("Khách hàng", order.customer && order.customer.name ? order.customer.name + " · " + order.customer_id : order.customer_id) +
                detailItem("Trạng thái", order.status) + detailItem("Tổng tiền", money(order.total_amount)) + detailItem("Ngày tạo", dateTime(order.created_at)) + detailItem("Ghi chú", order.note) +
                '</div><div class="dialog-section-title">Sản phẩm trong đơn</div><div class="table-wrap"><table><thead><tr><th>Sản phẩm</th><th>Số lượng</th><th>Đơn giá</th><th>Thành tiền</th></tr></thead><tbody>' +
                (items.map(function (item) { return "<tr><td>" + escapeHtml(item.product_name || item.product_id) + "</td><td>" + escapeHtml(item.quantity) + "</td><td>" + money(item.unit_price) + "</td><td>" + money(item.subtotal) + "</td></tr>"; }).join("") ||
                    '<tr><td colspan="4" class="table-state">Không có chi tiết sản phẩm.</td></tr>') + "</tbody></table></div>";
            showDialog("Đơn hàng " + orderId, html);
        } catch (error) {
            tableError(error);
        }
    }

    async function submitOrder(event) {
        event.preventDefault();
        const form = event.currentTarget;
        const feedback = qs("[data-order-feedback]");
        const button = qs("[data-submit-order]");
        const lines = qsa(".order-line", form).map(function (row) {
            return { product_id: qs(".order-product", row).value, quantity: Number(qs(".order-quantity", row).value) };
        }).filter(function (item) { return item.product_id && item.quantity > 0; });
        if (!lines.length) {
            setFeedback(feedback, "Chọn ít nhất một sản phẩm và số lượng hợp lệ.", true);
            return;
        }
        const payload = {
            customer_id: form.elements.customer_id.value,
            items: lines,
            note: form.elements.note.value.trim() || null
        };
        button.disabled = true;
        setFeedback(feedback, "", false);
        try {
            const data = await request("/api/orders", {
                method: "POST",
                headers: { "Idempotency-Key": "ORD-" + Date.now() + "-" + Math.random().toString(36).slice(2, 8) },
                body: JSON.stringify(payload)
            });
            const invoiceText = data.invoice ? " · Hóa đơn " + data.invoice.invoice_id : "";
            const message = "Tạo đơn " + data.order_id + " thành công" + invoiceText + ". Tổng tiền " + money(data.total_amount) + ".";
            setFeedback(feedback, message, false);
            notify("Đặt hàng thành công", message, false);
            form.reset();
            const container = qs("[data-order-lines]");
            if (container) container.innerHTML = "";
            addOrderLine();
            await Promise.all([loadOrders(1), loadProductsForForms()]);
        } catch (error) {
            console.error("[MiniERP API] Create order failed", error);
            const details = error.details ? Object.assign({}, error.details) : null;
            const missingProduct = details && details.product_id ? state.products.find(function (item) { return item.product_id === details.product_id; }) : null;
            if (missingProduct) details.product_name = missingProduct.name;
            const message = error.code === "INSUFFICIENT_STOCK" && missingProduct
                ? "Không đủ tồn kho cho " + missingProduct.name + ": cần " + details.requested_quantity + ", hiện còn " + details.available_quantity + "."
                : error.message;
            setFeedback(feedback, message, true, error.code, details);
            notify("Không thể tạo đơn hàng", message, true, error.code);
        } finally {
            button.disabled = false;
        }
    }

    function demoOrder(type) {
        const customer = qs("#order-customer");
        if (!customer || !customer.options.length || !customer.options[1]) {
            notify("Thiếu dữ liệu kiểm thử", "Không tìm thấy khách hàng hoạt động để tạo đơn.", true);
            return;
        }
        customer.value = state.customers[0] ? state.customers[0].customer_id : customer.options[1].value;
        const container = qs("[data-order-lines]");
        if (container) container.innerHTML = "";
        const productId = type === "stock" ? "SP009" : "SP001";
        addOrderLine(productId, type === "stock" ? 1 : 1);
        const note = qs("#order-note");
        if (note) note.value = type === "stock" ? "Kiểm thử tình huống hết hàng" : "Kiểm thử đặt hàng thành công";
        const form = qs("[data-order-form]");
        if (form) form.requestSubmit();
    }

    async function initSales() {
        addOrderLine();
        const form = qs("[data-order-form]");
        if (form) form.addEventListener("submit", submitOrder);
        qs("[data-add-order-item]")?.addEventListener("click", function () { addOrderLine(); });
        qs("[data-refresh-orders]")?.addEventListener("click", function () { loadOrders(state.orders.page); });
        qs("[data-orders-status]")?.addEventListener("change", function () { loadOrders(1); });
        qs("[data-orders-search]")?.addEventListener("input", debounce(function () { loadOrders(1); }, 250));
        qsa("[data-demo-order]").forEach(function (button) { button.addEventListener("click", function () { demoOrder(button.dataset.demoOrder); }); });
        const results = await Promise.allSettled([loadCustomers(), loadProductsForForms(), loadOrders(1)]);
        results.forEach(function (result) {
            if (result.status === "rejected") {
                console.error("[MiniERP API] Reference data failed", result.reason);
                notify("Không thể tải dữ liệu biểu mẫu", result.reason.message, true, result.reason.code);
            }
        });
    }

    function stockBadge(product) {
        const quantity = Number(product.stock_quantity);
        if (quantity <= 0) return '<span class="status-badge status-failed">HẾT HÀNG</span>';
        if (quantity <= 5) return '<span class="status-badge status-pending">SẮP HẾT</span>';
        return '<span class="status-badge status-success">CÒN HÀNG</span>';
    }

    async function loadInventorySummary() {
        const target = qs("[data-inventory-summary]");
        if (!target) return;
        const results = await Promise.allSettled([
            request("/api/products?page=1&page_size=1"),
            request("/api/products?page=1&page_size=1&stock_status=LOW_STOCK"),
            request("/api/products?page=1&page_size=1&stock_status=OUT_OF_STOCK")
        ]);
        if (results.some(function (result) { return result.status === "rejected"; })) {
            target.innerHTML = '<div class="notice notice-info">Một số chỉ số kho chưa tải được. Danh mục sản phẩm vẫn có thể được tra cứu riêng.</div>';
            results.filter(function (result) { return result.status === "rejected"; }).forEach(function (result) { tableError(result.reason); });
            return;
        }
        const total = results[0].value && results[0].value.pagination ? results[0].value.pagination.total_items : 0;
        const low = results[1].value && results[1].value.pagination ? results[1].value.pagination.total_items : 0;
        const out = results[2].value && results[2].value.pagination ? results[2].value.pagination.total_items : 0;
        target.innerHTML = [
            ["Số sản phẩm", total],
            ["Sắp hết hàng · tồn ≤ 5", low],
            ["Sản phẩm hết hàng", out]
        ].map(function (item) { return '<div class="inventory-metric"><span>' + item[0] + '</span><strong>' + escapeHtml(item[1] == null ? "—" : new Intl.NumberFormat("vi-VN").format(Number(item[1]))) + "</strong></div>"; }).join("");
    }

    async function loadImportProducts() {
        const select = qs("#import-product");
        if (!select) return;
        try {
            const data = await request("/api/products?page=1&page_size=100&is_active=1");
            const products = unwrapList(data).items;
            select.innerHTML = products.map(function (product) {
                return '<option value="' + escapeHtml(product.product_id) + '">' + escapeHtml(product.name) + " · " + escapeHtml(product.product_id) + " · tồn " + escapeHtml(product.stock_quantity) + "</option>";
            }).join("");
            if (!products.length) select.innerHTML = '<option value="">Không có sản phẩm hoạt động</option>';
        } catch (error) {
            select.innerHTML = '<option value="">Không thể tải sản phẩm</option>';
            notify("Không thể tải sản phẩm nhập kho", error.message, true, error.code);
        }
    }

    async function loadInventoryProducts(page) {
        state.productsPage.page = page || state.productsPage.page || 1;
        setTableState("[data-products-table]", "Đang tải sản phẩm…", 6);
        const params = new URLSearchParams({ page: String(state.productsPage.page), page_size: String(PAGE_SIZE) });
        const search = ((qs("[data-products-search]") || {}).value || "").trim();
        const stockStatus = (qs("[data-stock-filter]") || {}).value;
        if (search) params.set("search", search);
        if (stockStatus) params.set("stock_status", stockStatus);
        try {
            const data = await request("/api/products?" + params.toString());
            const result = unwrapList(data);
            state.products = result.items;
            const target = qs("[data-products-table]");
            if (target) target.innerHTML = result.items.length ? result.items.map(function (product) {
                return "<tr><td><span class=\"table-primary\">" + escapeHtml(product.name) + '</span><span class="table-secondary">' + escapeHtml(product.product_id) +
                    "</span></td><td>" + escapeHtml(product.sku) + "</td><td>" + escapeHtml(product.category || "—") + "</td><td>" + money(product.price) +
                    "</td><td><strong>" + escapeHtml(product.stock_quantity) + "</strong> " + escapeHtml(product.unit || "cái") + "</td><td>" + stockBadge(product) + "</td></tr>";
            }).join("") : '<tr><td colspan="6" class="table-state">Không tìm thấy sản phẩm.</td></tr>';
            if (result.pagination) {
                const count = qs("[data-products-count]");
                if (count) count.textContent = result.pagination.total_items + " sản phẩm";
                renderPagination("products", result.pagination, loadInventoryProducts);
            }
        } catch (error) {
            setTableState("[data-products-table]", "Không thể tải danh mục sản phẩm.", 6);
            tableError(error);
        }
    }

    async function loadMovements(page) {
        state.movements.page = page || state.movements.page || 1;
        setTableState("[data-movements-table]", "Đang tải lịch sử kho…", 7);
        const params = new URLSearchParams({ page: String(state.movements.page), page_size: String(PAGE_SIZE) });
        try {
            const data = await request("/api/inventory/movements?" + params.toString());
            const result = unwrapList(data);
            const target = qs("[data-movements-table]");
            if (target) target.innerHTML = result.items.length ? result.items.map(function (movement) {
                return "<tr><td>" + dateTime(movement.created_at) + "</td><td><strong>" + escapeHtml(movement.product_id) + "</strong></td><td>" +
                    statusBadge(movement.movement_type) + "</td><td>" + escapeHtml(movement.quantity) + "</td><td>" + escapeHtml(movement.stock_before) + " → " +
                    escapeHtml(movement.stock_after) + "</td><td>" + escapeHtml(movement.operation_id) + (movement.order_id ? '<span class="table-secondary">' + escapeHtml(movement.order_id) + "</span>" : "") +
                    "</td><td>" + escapeHtml(movement.reason || "—") + "</td></tr>";
            }).join("") : '<tr><td colspan="7" class="table-state">Chưa có biến động kho.</td></tr>';
            if (result.pagination) renderPagination("movements", result.pagination, loadMovements);
        } catch (error) {
            setTableState("[data-movements-table]", "Không thể tải lịch sử kho.", 7);
            tableError(error);
        }
    }

    async function submitImport(event) {
        event.preventDefault();
        const form = event.currentTarget;
        const feedback = qs("[data-import-feedback]");
        const quantity = Number(form.elements.quantity.value);
        const payload = {
            product_id: form.elements.product_id.value,
            quantity: quantity,
            operation_id: "IMPORT-" + Date.now() + "-" + Math.random().toString(36).slice(2, 7),
            reason: form.elements.reason.value.trim() || null
        };
        try {
            const data = await request("/api/inventory/import", { method: "POST", body: JSON.stringify(payload) });
            notify("Nhập kho thành công", "Đã ghi nhận thao tác " + data.operation_id + ".", false);
            setFeedback(feedback, "Nhập kho thành công. Tồn kho và lịch sử đã được cập nhật.", false);
            form.reset();
            await Promise.all([loadInventoryProducts(1), loadMovements(1), loadInventorySummary(), loadImportProducts()]);
        } catch (error) {
            console.error("[MiniERP API] Stock import failed", error);
            setFeedback(feedback, error.message, true, error.code, error.details);
            notify("Không thể nhập kho", error.message, true, error.code);
        }
    }

    async function submitProduct(event) {
        event.preventDefault();
        const form = event.currentTarget;
        const feedback = qs("[data-product-feedback]");
        const payload = {
            sku: form.elements.sku.value.trim(),
            name: form.elements.name.value.trim(),
            category: form.elements.category.value.trim() || null,
            price: Number(form.elements.price.value),
            stock_quantity: Number(form.elements.stock_quantity.value),
            unit: form.elements.unit.value.trim() || "cái"
        };
        try {
            const product = await request("/api/products", { method: "POST", body: JSON.stringify(payload) });
            notify("Đã thêm sản phẩm", product.name + " · " + product.product_id, false);
            setFeedback(feedback, "Tạo sản phẩm thành công: " + product.product_id, false);
            form.reset();
            const dialog = qs("[data-product-dialog]");
            if (dialog) dialog.close();
            await Promise.all([loadInventoryProducts(1), loadInventorySummary(), loadImportProducts()]);
        } catch (error) {
            console.error("[MiniERP API] Product create failed", error);
            setFeedback(feedback, error.message, true, error.code, error.details);
            notify("Không thể tạo sản phẩm", error.message, true, error.code);
        }
    }

    async function initInventory() {
        qs("[data-refresh-inventory]")?.addEventListener("click", function () {
            Promise.all([loadInventorySummary(), loadInventoryProducts(state.productsPage.page), loadMovements(state.movements.page)]);
        });
        qs("[data-refresh-movements]")?.addEventListener("click", function () { loadMovements(state.movements.page); });
        qs("[data-products-search]")?.addEventListener("input", debounce(function () { loadInventoryProducts(1); }, 250));
        qs("[data-stock-filter]")?.addEventListener("change", function () { loadInventoryProducts(1); });
        qs("[data-import-form]")?.addEventListener("submit", submitImport);
        qs("[data-product-form]")?.addEventListener("submit", submitProduct);
        qs("[data-open-product-form]")?.addEventListener("click", function () {
            const dialog = qs("[data-product-dialog]");
            if (dialog) dialog.showModal();
        });
        qs("[data-open-import-dialog]")?.addEventListener("click", function () {
            const dialog = qs("[data-import-dialog]");
            if (dialog) dialog.showModal();
        });
        qs("[data-import-form]")?.addEventListener("reset", function () { setFeedback(qs("[data-import-feedback]"), "", false); });
        await Promise.all([loadInventorySummary(), loadInventoryProducts(1), loadMovements(1), loadImportProducts()]);
    }

    async function loadInvoices(page, options) {
        state.invoicesPage.page = page || state.invoicesPage.page || 1;
        setTableState("[data-invoices-table]", "Đang tải hóa đơn…", 8);
        const params = new URLSearchParams({ page: String(state.invoicesPage.page), page_size: String(PAGE_SIZE) });
        const status = (qs("[data-invoice-status]") || {}).value;
        const search = ((qs("[data-invoices-search]") || {}).value || "").trim();
        if (status) params.set("payment_status", status);
        if (/^INV[\w-]*$/i.test(search)) params.set("invoice_id", search);
        else if (/^ORD[\w-]*$/i.test(search)) params.set("order_id", search);
        else if (/^KH[\w-]*$/i.test(search)) params.set("customer_id", search);
        try {
            const data = await request("/api/invoices?" + params.toString());
            const result = unwrapList(data);
            state.invoices = result.items;
            const target = qs("[data-invoices-table]");
            const term = search.toLowerCase();
            const rows = result.items.filter(function (invoice) {
                return !term || [invoice.invoice_id, invoice.order_id, invoice.customer_id].some(function (value) { return String(value || "").toLowerCase().includes(term); });
            });
            if (target) target.innerHTML = rows.length ? rows.map(function (invoice) {
                const customer = state.customers.find(function (item) { return item.customer_id === invoice.customer_id; });
                return "<tr><td><strong>" + escapeHtml(invoice.invoice_id) + "</strong></td><td>" + escapeHtml(invoice.order_id) + "</td><td>" +
                    escapeHtml(customer ? customer.name : invoice.customer_id) + (customer ? '<span class="table-secondary">' + escapeHtml(invoice.customer_id) + "</span>" : "") +
                    "</td><td>" + money(invoice.total_amount) + "</td><td>" + statusBadge(invoice.payment_status) +
                    '</td><td>' + dateTime(invoice.issued_at) + "</td><td>" + dateTime(invoice.paid_at) +
                    '</td><td><button class="table-action" data-view-invoice="' + escapeHtml(invoice.invoice_id) + '">Chi tiết</button></td></tr>';
            }).join("") : '<tr><td colspan="8" class="table-state">Không tìm thấy hóa đơn.</td></tr>';
            qsa("[data-view-invoice]").forEach(function (button) {
                button.addEventListener("click", function () { viewInvoice(button.dataset.viewInvoice); });
            });
            if (result.pagination) {
                const count = qs("[data-invoices-count]");
                if (count) count.textContent = result.pagination.total_items + " hóa đơn";
                renderPagination("invoices", result.pagination, loadInvoices);
            }
            if (qs("#payment-invoice")) {
                try {
                    const unpaid = await request("/api/invoices?page=1&page_size=100&payment_status=UNPAID");
                    state.invoices = unwrapList(unpaid).items;
                    updatePaymentInvoiceOptions();
                } catch (error) {
                    const select = qs("#payment-invoice");
                    if (select) select.innerHTML = '<option value="">Không thể tải hóa đơn</option>';
                    notify("Không thể tải hóa đơn chưa thanh toán", error.message, true, error.code);
                }
            }
        } catch (error) {
            setTableState("[data-invoices-table]", "Không thể tải danh sách hóa đơn.", 8);
            tableError(error);
        }
    }

    async function viewInvoice(invoiceId) {
        try {
            const invoice = await request("/api/invoices/" + encodeURIComponent(invoiceId));
            const customer = state.customers.find(function (item) { return item.customer_id === invoice.customer_id; });
            const html = '<div class="detail-grid">' + detailItem("Mã hóa đơn", invoice.invoice_id) + detailItem("Mã đơn hàng", invoice.order_id) +
                detailItem("Khách hàng", customer ? customer.name + " · " + invoice.customer_id : invoice.customer_id) + detailItem("Tổng tiền", money(invoice.total_amount)) +
                detailItem("Trạng thái thanh toán", invoice.payment_status) + detailItem("Trạng thái hóa đơn", invoice.invoice_status) +
                detailItem("Ngày phát hành", dateTime(invoice.issued_at)) + detailItem("Ngày thanh toán", dateTime(invoice.paid_at)) + "</div>";
            showDialog("Hóa đơn " + invoiceId, html);
        } catch (error) {
            tableError(error);
        }
    }

    function updatePaymentInvoiceOptions() {
        const select = qs("#payment-invoice");
        if (!select) return;
        const current = select.value;
        select.innerHTML = '<option value="">Chọn hóa đơn chưa thanh toán</option>' + state.invoices.filter(function (invoice) {
            return invoice.payment_status === "UNPAID" && invoice.invoice_status === "ACTIVE";
        }).map(function (invoice) {
            return '<option value="' + escapeHtml(invoice.invoice_id) + '" data-amount="' + escapeHtml(invoice.total_amount) + '" data-order="' + escapeHtml(invoice.order_id) + '"' +
                (current === invoice.invoice_id ? " selected" : "") + ">" + escapeHtml(invoice.invoice_id) + " · " + escapeHtml(invoice.order_id) + " · " + money(invoice.total_amount) + "</option>";
        }).join("");
        if (select.options.length === 1) select.innerHTML = '<option value="">Không có hóa đơn chưa thanh toán</option>';
        syncPaymentAmount();
    }

    function syncPaymentAmount() {
        const select = qs("#payment-invoice");
        const option = select && select.selectedOptions[0];
        const amount = option && option.dataset.amount ? option.dataset.amount : "";
        const input = qs("#payment-amount");
        const total = qs("[data-payment-invoice-total]");
        if (input && amount) input.value = amount;
        if (input && !amount) input.value = "";
        if (total) total.textContent = amount ? money(amount) : "—";
    }

    async function loadPayments(page) {
        state.payments.page = page || state.payments.page || 1;
        setTableState("[data-payments-table]", "Đang tải giao dịch…", 6);
        const params = new URLSearchParams({ page: String(state.payments.page), page_size: String(PAGE_SIZE) });
        const search = ((qs("[data-payments-search]") || {}).value || "").trim();
        const method = (qs("[data-payment-method-filter]") || {}).value;
        if (method) params.set("payment_method", method);
        if (/^INV[\w-]*$/i.test(search)) params.set("invoice_id", search);
        else if (/^PAY[\w-]*$/i.test(search)) params.set("payment_id", search);
        else if (search) params.set("transaction_code", search);
        try {
            const data = await request("/api/payments?" + params.toString());
            const result = unwrapList(data);
            const target = qs("[data-payments-table]");
            if (target) target.innerHTML = result.items.length ? result.items.map(function (payment) {
                return "<tr><td><strong>" + escapeHtml(payment.transaction_code) + '</strong><span class="table-secondary">' + escapeHtml(payment.payment_id) +
                    "</span></td><td>" + escapeHtml(payment.invoice_id) + "</td><td>" + escapeHtml(payment.payment_method === "CASH" ? "Tiền mặt" : "Chuyển khoản") +
                    "</td><td>" + money(payment.amount) + "</td><td>" + statusBadge(payment.status) + "</td><td>" + dateTime(payment.confirmed_at || payment.created_at) + "</td></tr>";
            }).join("") : '<tr><td colspan="6" class="table-state">Chưa có giao dịch phù hợp.</td></tr>';
            if (result.pagination) {
                const count = qs("[data-payments-count]");
                if (count) count.textContent = result.pagination.total_items + " giao dịch";
                renderPagination("payments", result.pagination, loadPayments);
            }
        } catch (error) {
            setTableState("[data-payments-table]", "Không thể tải lịch sử giao dịch.", 6);
            tableError(error);
        }
    }

    async function submitPayment(event) {
        event.preventDefault();
        const form = event.currentTarget;
        const feedback = qs("[data-payment-feedback]");
        const button = qs("[data-submit-payment]");
        const payload = {
            invoice_id: form.elements.invoice_id.value,
            transaction_code: form.elements.transaction_code.value.trim(),
            amount: Number(form.elements.amount.value),
            payment_method: form.elements.payment_method.value
        };
        button.disabled = true;
        try {
            const data = await request("/api/payments/confirm", {
                method: "POST",
                headers: { "Idempotency-Key": "PAY-" + Date.now() + "-" + Math.random().toString(36).slice(2, 8) },
                body: JSON.stringify(payload)
            });
            const message = "Xác nhận giao dịch " + data.transaction_code + " thành công. Hóa đơn " + data.invoice_id + " đã " + data.invoice_status + ".";
            setFeedback(feedback, message, false);
            notify("Thanh toán thành công", message, false);
            form.elements.transaction_code.value = "";
            await Promise.all([loadPayments(1), loadInvoices(1)]);
        } catch (error) {
            console.error("[MiniERP API] Confirm payment failed", error);
            setFeedback(feedback, error.message, true, error.code, error.details);
            notify("Không thể xác nhận thanh toán", error.message, true, error.code);
        } finally {
            button.disabled = false;
        }
    }

    async function demoDuplicatePayment() {
        const select = qs("#payment-invoice");
        const invoice = select && select.selectedOptions[0];
        if (!invoice || !invoice.value) {
            notify("Không có hóa đơn phù hợp", "Cần có một hóa đơn chưa thanh toán để thử giao dịch trùng.", true);
            return;
        }
        try {
            const data = await request("/api/payments?page=1&page_size=100");
            const previousPayment = unwrapList(data).items[0];
            if (!previousPayment || !previousPayment.transaction_code) {
                notify("Chưa có mã giao dịch cũ", "Hãy xác nhận ít nhất một giao dịch trước, sau đó chạy lại kiểm thử trùng mã.", false);
                return;
            }
            qs("#transaction-code").value = previousPayment.transaction_code;
            syncPaymentAmount();
            const feedback = qs("[data-payment-feedback]");
            setFeedback(feedback, "Đang thử dùng lại mã " + previousPayment.transaction_code + " đã có trong lịch sử.", false);
            const form = qs("[data-payment-form]");
            if (form) form.requestSubmit();
        } catch (error) {
            notify("Không thể chuẩn bị kiểm thử trùng mã", error.message, true, error.code);
        }
    }

    async function initInvoices() {
        qs("[data-refresh-invoices]")?.addEventListener("click", function () { loadInvoices(state.invoicesPage.page); });
        qs("[data-invoice-status]")?.addEventListener("change", function () { loadInvoices(1); });
        qs("[data-invoices-search]")?.addEventListener("input", debounce(function () { loadInvoices(1); }, 250));
        try {
            await loadCustomers(true);
        } catch (error) {
            notify("Không thể tải tên khách hàng", error.message, true, error.code);
        }
        await loadInvoices(1);
    }

    async function initPayments() {
        qs("[data-payment-form]")?.addEventListener("submit", submitPayment);
        qs("#payment-invoice")?.addEventListener("change", syncPaymentAmount);
        qs("[data-refresh-payments]")?.addEventListener("click", function () { Promise.all([loadPayments(state.payments.page), loadInvoices(1)]); });
        qs("[data-payment-method-filter]")?.addEventListener("change", function () { loadPayments(1); });
        qs("[data-payments-search]")?.addEventListener("input", debounce(function () { loadPayments(1); }, 250));
        qs("[data-demo-duplicate]")?.addEventListener("click", demoDuplicatePayment);
        await Promise.all([loadInvoices(1), loadPayments(1)]);
    }

    async function loadLogs(page) {
        state.logs.page = page || state.logs.page || 1;
        setTableState("[data-logs-table]", "Đang tải nhật ký tích hợp…", 9);
        const params = new URLSearchParams({ page: String(state.logs.page), page_size: String(PAGE_SIZE) });
        const correlation = ((qs("[data-logs-correlation]") || {}).value || "").trim();
        const targetService = (qs("[data-logs-target]") || {}).value;
        const status = (qs("[data-logs-status]") || {}).value;
        if (correlation) params.set("correlation_id", correlation);
        if (targetService) params.set("target_service", targetService);
        if (status) params.set("status", status);
        try {
            const data = await request("/api/integration/logs?" + params.toString());
            const result = unwrapList(data);
            const target = qs("[data-logs-table]");
            if (target) target.innerHTML = result.items.length ? result.items.map(function (log) {
                return "<tr><td>" + dateTime(log.created_at) + "</td><td><code>" + escapeHtml(log.correlation_id) + "</code></td><td>" +
                    escapeHtml(log.source_service) + "</td><td>" + escapeHtml(log.target_service) + '</td><td><strong>' + escapeHtml(log.operation) + '</strong><span class="table-secondary">' +
                    escapeHtml(log.http_method) + " " + escapeHtml(log.endpoint) + "</span></td><td>" + escapeHtml(log.http_status || "—") +
                    "</td><td>" + escapeHtml(log.duration_ms == null ? "—" : log.duration_ms + " ms") + "</td><td>" + statusBadge(log.status) +
                    '</td><td><button class="table-action" data-view-log="' + escapeHtml(log.log_id) + '">Payload</button></td></tr>';
            }).join("") : '<tr><td colspan="9" class="table-state">Chưa có nhật ký phù hợp.</td></tr>';
            qsa("[data-view-log]").forEach(function (button) {
                button.addEventListener("click", function () { viewLog(button.dataset.viewLog); });
            });
            if (result.pagination) {
                const count = qs("[data-logs-count]");
                if (count) count.textContent = result.pagination.total_items + " bản ghi";
                renderPagination("logs", result.pagination, loadLogs);
            }
        } catch (error) {
            setTableState("[data-logs-table]", "Không thể tải nhật ký tích hợp.", 9);
            tableError(error);
        }
    }

    async function viewLog(logId) {
        try {
            const log = await request("/api/integration/logs/" + encodeURIComponent(logId));
            const html = '<div class="detail-grid">' + detailItem("Correlation ID", log.correlation_id) + detailItem("Thao tác", log.operation) +
                detailItem("Nguồn → đích", (log.source_service || "—") + " → " + (log.target_service || "—")) +
                detailItem("Endpoint", (log.http_method || "") + " " + (log.endpoint || "")) + detailItem("HTTP status", log.http_status) +
                detailItem("Thời gian phản hồi", log.duration_ms == null ? "—" : log.duration_ms + " ms") + detailItem("Kết quả", log.status) +
                detailItem("Thời điểm", dateTime(log.created_at)) + "</div><div class=\"dialog-section-title\">Request payload</div><pre class=\"json-block\">" +
                escapeHtml(prettyJson(log.request_payload)) + '</pre><div class="dialog-section-title">Response payload</div><pre class="json-block">' +
                escapeHtml(prettyJson(log.response_payload)) + "</pre>";
            showDialog("Nhật ký " + logId, html);
        } catch (error) {
            tableError(error);
        }
    }

    async function loadWorkflows(page) {
        state.workflows.page = page || state.workflows.page || 1;
        setTableState("[data-workflows-table]", "Đang tải workflows…", 8);
        const params = new URLSearchParams({ page: String(state.workflows.page), page_size: String(PAGE_SIZE) });
        const status = (qs("[data-workflow-status]") || {}).value;
        if (status) params.set("status", status);
        try {
            const data = await request("/api/integration/workflows?" + params.toString());
            const result = unwrapList(data);
            const target = qs("[data-workflows-table]");
            if (target) target.innerHTML = result.items.length ? result.items.map(function (workflow) {
                return "<tr><td><strong>" + escapeHtml(workflow.workflow_id) + '</strong><span class="table-secondary">' + escapeHtml(workflow.correlation_id) +
                    "</span></td><td>" + escapeHtml(workflow.workflow_type) + "</td><td>" + escapeHtml(workflow.order_id || "—") +
                    (workflow.invoice_id ? '<span class="table-secondary">' + escapeHtml(workflow.invoice_id) + "</span>" : "") + "</td><td>" +
                    escapeHtml(workflow.current_step) + "</td><td>" + escapeHtml(workflow.retry_count) + "</td><td>" + dateTime(workflow.updated_at) +
                    "</td><td>" + statusBadge(workflow.status) + '</td><td><button class="table-action" data-view-workflow="' + escapeHtml(workflow.workflow_id) + '">Chi tiết</button></td></tr>';
            }).join("") : '<tr><td colspan="8" class="table-state">Chưa có workflow phù hợp.</td></tr>';
            qsa("[data-view-workflow]").forEach(function (button) {
                button.addEventListener("click", function () { viewWorkflow(button.dataset.viewWorkflow); });
            });
            if (result.pagination) {
                const count = qs("[data-workflows-count]");
                if (count) count.textContent = result.pagination.total_items + " quy trình Saga";
                renderPagination("workflows", result.pagination, loadWorkflows);
            }
        } catch (error) {
            setTableState("[data-workflows-table]", "Không thể tải trạng thái workflow.", 8);
            tableError(error);
        }
    }

    async function viewWorkflow(workflowId) {
        try {
            const workflow = await request("/api/integration/workflows/" + encodeURIComponent(workflowId));
            const html = '<div class="detail-grid">' + detailItem("Workflow ID", workflow.workflow_id) + detailItem("Loại", workflow.workflow_type) +
                detailItem("Trạng thái", workflow.status) + detailItem("Bước hiện tại", workflow.current_step) +
                detailItem("Correlation ID", workflow.correlation_id) + detailItem("Đơn hàng", workflow.order_id) +
                detailItem("Hóa đơn", workflow.invoice_id) + detailItem("Số lần thử lại", workflow.retry_count) +
                detailItem("Tạo lúc", dateTime(workflow.created_at)) + detailItem("Cập nhật lúc", dateTime(workflow.updated_at)) +
                detailItem("Lỗi gần nhất", workflow.last_error) + "</div>";
            showDialog("Workflow " + workflowId, html);
        } catch (error) {
            tableError(error);
        }
    }

    async function recoverWorkflows() {
        const button = qs("[data-recover-workflows]");
        if (button) button.disabled = true;
        try {
            const data = await request("/api/integration/workflows/recover", { method: "POST", body: JSON.stringify({}) });
            notify("Đã chạy khôi phục", "Số workflow được khôi phục: " + (data.recovered_count || 0) + ".", false);
            await Promise.all([loadWorkflows(1), loadLogs(1)]);
        } catch (error) {
            console.error("[MiniERP API] Workflow recovery failed", error);
            notify("Không thể khôi phục workflow", error.message, true, error.code);
        } finally {
            if (button) button.disabled = false;
        }
    }

    async function initLogs() {
        qsa("[data-monitor-tab-button]").forEach(function (button) {
            button.addEventListener("click", function () {
                const selected = button.dataset.monitorTabButton;
                qsa("[data-monitor-tab-button]").forEach(function (tab) {
                    const active = tab === button;
                    tab.classList.toggle("active", active);
                    tab.setAttribute("aria-selected", String(active));
                });
                qsa("[data-monitor-panel]").forEach(function (panel) {
                    panel.hidden = panel.dataset.monitorPanel !== selected;
                });
            });
        });
        qs("[data-refresh-logs]")?.addEventListener("click", function () {
            Promise.all([loadLogs(state.logs.page), loadWorkflows(state.workflows.page)]);
        });
        qs("[data-logs-target]")?.addEventListener("change", function () { loadLogs(1); });
        qs("[data-logs-status]")?.addEventListener("change", function () { loadLogs(1); });
        qs("[data-logs-correlation]")?.addEventListener("input", debounce(function () { loadLogs(1); }, 250));
        qs("[data-workflow-status]")?.addEventListener("change", function () { loadWorkflows(1); });
        qs("[data-recover-workflows]")?.addEventListener("click", recoverWorkflows);
        await Promise.all([loadLogs(1), loadWorkflows(1)]);
    }

    function debounce(callback, delay) {
        let timer = 0;
        return function () {
            const args = arguments;
            window.clearTimeout(timer);
            timer = window.setTimeout(function () { callback.apply(null, args); }, delay);
        };
    }

    function initDialogs() {
        qsa("[data-dialog-close]").forEach(function (button) {
            button.addEventListener("click", function () {
                const dialog = button.closest("dialog");
                if (dialog) dialog.close();
            });
        });
        qsa("dialog").forEach(function (dialog) {
            dialog.addEventListener("click", function (event) {
                if (event.target === dialog) dialog.close();
            });
        });
    }

    document.addEventListener("DOMContentLoaded", function () {
        initDialogs();
        const page = document.body.dataset.page;
        if (page === "home") {
            loadHome();
            qs("[data-refresh-home]")?.addEventListener("click", loadHome);
        } else if (page === "dashboard") {
            loadDashboard();
            qs("[data-refresh-dashboard]")?.addEventListener("click", loadDashboard);
        } else if (page === "sales") {
            initSales();
        } else if (page === "inventory") {
            initInventory();
        } else if (page === "invoices") {
            initInvoices();
        } else if (page === "payments") {
            initPayments();
        } else if (page === "logs") {
            initLogs();
        }
    });
}());
