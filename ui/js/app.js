const scheduleDateInput = document.getElementById("schedDate");
if (scheduleDateInput && !scheduleDateInput.value) {
  const tomorrow = new Date();
  tomorrow.setDate(tomorrow.getDate() + 1);
  scheduleDateInput.value = [
    tomorrow.getFullYear(),
    String(tomorrow.getMonth() + 1).padStart(2, "0"),
    String(tomorrow.getDate()).padStart(2, "0"),
  ].join("-");
}

const banner = document.getElementById("banner");
let reschedulingAppt = null;

function setBanner(type, text) {
  banner.className = `banner ${type || "info"}`;
  banner.textContent = text;
}

function switchTab(tabName) {
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.tab === tabName);
  });
  document.querySelectorAll(".panel").forEach((panel) => {
    panel.classList.toggle("active", panel.id === `panel-${tabName}`);
  });
}

function statusBadge(status) {
  const map = {
    booked: "已預約",
    completed: "已完成",
    cancelled: "已取消",
    pending: "待取貨",
    picked_up: "已取貨",
  };
  const span = document.createElement("span");
  span.className = `badge ${status}`;
  span.textContent = map[status] || status;
  return span;
}

function selectTreatmentForBooking(treatmentId, treatmentName) {
  const treatmentEl = document.getElementById("apptTreatment");
  if (treatmentEl) {
    treatmentEl.value = String(treatmentId);
  }
  switchTab("appointments");
  setBanner("info", `已帶入療程項目：${treatmentName}`);
}

function startReschedule(item) {
  reschedulingAppt = item;
  switchTab("schedules");
  setBanner(
    "info",
    `正在為 #${item.id}（${item.customer_name}）改期：請點擊下方「可預約」班表卡片的新時段`
  );
}

async function pickScheduleSlot(slot) {
  if (reschedulingAppt) {
    const target = reschedulingAppt;
    reschedulingAppt = null;

    const res = await fetch(`/api/appointments/${target.id}/reschedule`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        appt_date: slot.work_date,
        time_slot: slot.time_slot,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      setBanner("error", data.message || "改期失敗");
      return;
    }

    switchTab("appointments");
    setBanner(
      "ok",
      `已將 #${target.id}（${target.customer_name}）改期至 ${data.item.appt_date} ${data.item.time_slot}`
    );
    await refreshAll(true);
    return;
  }

  const therapistEl = document.getElementById("apptTherapist");
  const dateEl = document.getElementById("apptDate");
  const slotEl = document.getElementById("apptSlot");

  if (therapistEl) therapistEl.value = String(slot.therapist_id);
  if (dateEl) dateEl.value = slot.work_date;
  if (slotEl) slotEl.value = slot.time_slot;

  switchTab("appointments");
  setBanner(
    "info",
    `已帶入班表時段：${slot.therapist_name}｜${slot.work_date} ${slot.time_slot}（請確認療程與客戶資料）`
  );
}

function filterScheduleByTherapist(therapistId) {
  document.getElementById("schedFilterTherapist").value = String(therapistId);
  switchTab("schedules");
  loadSchedules();
}

function pickProduct(productId, productName) {
  document.getElementById("orderProduct").value = String(productId);
  document.getElementById("orderQty").value = "1";
  setBanner("info", `已選取副產品：${productName}`);
}

async function restockProduct(productId, productName) {
  const input = window.prompt(`請輸入「${productName}」的補貨數量：`, "5");
  if (input === null) return;

  const qty = Number(input.trim());
  if (!Number.isInteger(qty) || qty <= 0) {
    setBanner("error", "請輸入大於 0 的整數補貨數量");
    return;
  }

  const res = await fetch(`/api/products/${productId}/restock`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ quantity: qty }),
  });
  const data = await res.json();
  if (!res.ok) {
    setBanner("error", data.message || "補貨失敗");
    return;
  }

  setBanner("ok", `已為「${data.item.name}」補貨 +${qty}，目前庫存 ${data.item.stock} 件`);
  await refreshAll(true);
}

async function loadOverview() {
  const res = await fetch("/api/overview");
  const data = await res.json();
  const s = data.summary;

  document.getElementById("kpiBooked").textContent = s.booked_count;
  document.getElementById("kpiCompleted").textContent = s.completed_count;
  document.getElementById("kpiPendingOrders").textContent = s.pending_order_count;
  document.getElementById("kpiRevenue").textContent = `$${Number(s.estimated_revenue).toLocaleString()}`;

  const { therapists, treatments, products } = data.catalog;

  const fillSelect = (id, list, formatter, includeAllOption = false) => {
    const el = document.getElementById(id);
    if (!el) return;
    const prev = el.value;
    el.innerHTML = "";
    if (includeAllOption) {
      const allOpt = document.createElement("option");
      allOpt.value = "";
      allOpt.textContent = "全部治療師";
      el.appendChild(allOpt);
    }
    for (const item of list) {
      const opt = document.createElement("option");
      opt.value = item.id;
      opt.textContent = formatter(item);
      el.appendChild(opt);
    }
    if (prev && [...el.options].some((o) => o.value === prev)) {
      el.value = prev;
    }
  };

  fillSelect("apptTherapist", therapists, (t) => `${t.name}（${t.title}）`);
  fillSelect("schedTherapist", therapists, (t) => `${t.name} — ${t.specialty}`);
  fillSelect("schedFilterTherapist", therapists, (t) => t.name, true);
  fillSelect("apptTreatment", treatments, (tr) => `${tr.name}（${tr.duration_mins}分 / $${tr.price}）`);
  fillSelect("orderProduct", products, (p) => `${p.name}（$${p.price}｜庫存 ${p.stock}）`);

  const teamList = document.getElementById("therapistList");
  teamList.innerHTML = "";
  for (const t of therapists) {
    const item = document.createElement("div");
    item.className = "team-item";

    const info = document.createElement("div");
    const head = document.createElement("div");
    const nameSpan = document.createElement("span");
    nameSpan.className = "team-name";
    nameSpan.textContent = t.name;
    const roleSpan = document.createElement("span");
    roleSpan.className = "team-role";
    roleSpan.textContent = t.title;
    head.append(nameSpan, roleSpan);

    const spec = document.createElement("div");
    spec.className = "team-spec";
    spec.textContent = `專長：${t.specialty}`;
    info.append(head, spec);

    const btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = "看班表";
    btn.onclick = () => filterScheduleByTherapist(t.id);

    item.append(info, btn);
    teamList.appendChild(item);
  }

  const trBody = document.getElementById("treatmentBody");
  trBody.innerHTML = "";
  for (const item of treatments) {
    const tr = document.createElement("tr");
    [item.name, `${item.duration_mins} 分鐘`, `$${item.price}`].forEach((val) => {
      const td = document.createElement("td");
      td.textContent = val;
      tr.appendChild(td);
    });
    const tdAct = document.createElement("td");
    const pickBtn = document.createElement("button");
    pickBtn.type = "button";
    pickBtn.className = "action-btn";
    pickBtn.textContent = "選用";
    pickBtn.onclick = () => selectTreatmentForBooking(item.id, item.name);
    tdAct.appendChild(pickBtn);
    tr.appendChild(tdAct);
    trBody.appendChild(tr);
  }

  const catGrid = document.getElementById("productCatalog");
  catGrid.innerHTML = "";
  for (const p of products) {
    const card = document.createElement("div");
    card.className = "prod-card";

    const thumb = document.createElement("div");
    thumb.className = "prod-thumb";
    if (p.category.includes("護具")) thumb.classList.add("gear");
    if (p.category.includes("復健")) thumb.classList.add("rehab");

    const catTag = document.createElement("span");
    catTag.textContent = p.category;
    const stockTag = document.createElement("span");
    stockTag.textContent = p.stock <= 3 ? `低庫存 ${p.stock}` : `庫存 ${p.stock}`;
    thumb.append(catTag, stockTag);

    const body = document.createElement("div");
    body.className = "prod-body";

    const title = document.createElement("div");
    title.className = "prod-title";
    title.textContent = p.name;

    const meta = document.createElement("div");
    meta.className = "prod-meta";
    meta.textContent = `單價 $${p.price}｜現貨 ${p.stock} 件`;

    const footer = document.createElement("div");
    footer.className = "prod-footer";

    const price = document.createElement("span");
    price.className = "prod-price";
    price.textContent = `$${p.price}`;

    const btnGroup = document.createElement("div");
    btnGroup.style.display = "flex";
    btnGroup.style.gap = "6px";

    const restockBtn = document.createElement("button");
    restockBtn.type = "button";
    restockBtn.className = "action-btn";
    restockBtn.textContent = "補貨";
    restockBtn.onclick = () => restockProduct(p.id, p.name);

    const pickBtn = document.createElement("button");
    pickBtn.type = "button";
    pickBtn.className = "action-btn";
    pickBtn.textContent = "選購";
    pickBtn.disabled = p.stock <= 0;
    pickBtn.onclick = () => pickProduct(p.id, p.name);

    btnGroup.append(restockBtn, pickBtn);
    footer.append(price, btnGroup);
    body.append(title, meta, footer);
    card.append(thumb, body);
    catGrid.appendChild(card);
  }
}

async function loadAppointments() {
  const status = document.getElementById("filterStatus").value;
  const query = document.getElementById("filterQuery").value.trim();
  const params = new URLSearchParams({ status });
  if (query) params.set("query", query);

  const res = await fetch(`/api/appointments?${params.toString()}`);
  const data = await res.json();
  const tbody = document.getElementById("apptBody");
  tbody.innerHTML = "";

  for (const item of data.items || []) {
    const tr = document.createElement("tr");
    const isBooked = item.status === "booked";
    if (!isBooked) {
      tr.classList.add("row-muted");
    }

    const tdId = document.createElement("td");
    tdId.textContent = item.id;

    const tdWhen = document.createElement("td");
    tdWhen.textContent = `${item.appt_date} ${item.time_slot}`;

    const tdCust = document.createElement("td");
    tdCust.textContent = `${item.customer_name} (${item.customer_phone})`;

    const tdTher = document.createElement("td");
    tdTher.textContent = item.therapist_name;

    const tdTreat = document.createElement("td");
    tdTreat.textContent = `${item.treatment_name} ($${item.price})`;

    const tdComp = document.createElement("td");
    tdComp.textContent = item.complaint || "-";

    const tdStatus = document.createElement("td");
    tdStatus.appendChild(statusBadge(item.status));

    const tdAct = document.createElement("td");
    if (isBooked) {
      const reschedBtn = document.createElement("button");
      reschedBtn.type = "button";
      reschedBtn.className = "action-btn";
      reschedBtn.textContent = "改期";
      reschedBtn.onclick = () => startReschedule(item);

      const doneBtn = document.createElement("button");
      doneBtn.type = "button";
      doneBtn.className = "action-btn";
      doneBtn.textContent = "完成";
      doneBtn.onclick = () => apptAction(item.id, "complete", "已標記療程完成");

      const cancelBtn = document.createElement("button");
      cancelBtn.type = "button";
      cancelBtn.className = "action-btn";
      cancelBtn.textContent = "取消";
      cancelBtn.onclick = () => apptAction(item.id, "cancel", "已取消預約並釋出時段");

      tdAct.append(reschedBtn, doneBtn, cancelBtn);
    } else {
      const inactiveSpan = document.createElement("span");
      inactiveSpan.textContent = "已結案";
      tdAct.appendChild(inactiveSpan);
    }

    tr.append(tdId, tdWhen, tdCust, tdTher, tdTreat, tdComp, tdStatus, tdAct);
    tbody.appendChild(tr);
  }
}

async function submitAppointment() {
  const apptDate = document.getElementById("apptDate").value.trim();
  const timeSlot = document.getElementById("apptSlot").value.trim();
  if (!apptDate || !timeSlot) {
    setBanner("error", "請先從「班表」挑選可預約時段，再建立預約");
    return;
  }

  const payload = {
    therapist_id: Number(document.getElementById("apptTherapist").value),
    treatment_id: Number(document.getElementById("apptTreatment").value),
    appt_date: apptDate,
    time_slot: timeSlot,
    customer_name: document.getElementById("apptName").value,
    customer_phone: document.getElementById("apptPhone").value,
    complaint: document.getElementById("apptComplaint").value,
  };

  const res = await fetch("/api/appointments", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) {
    setBanner("error", data.message || "預約失敗");
    return;
  }

  document.getElementById("apptDate").value = "";
  document.getElementById("apptSlot").value = "";
  document.getElementById("apptName").value = "";
  document.getElementById("apptPhone").value = "";
  document.getElementById("apptComplaint").value = "";
  setBanner("ok", `已為 ${data.item.customer_name} 預約 ${data.item.appt_date} ${data.item.time_slot}`);
  await refreshAll(true);
}

async function apptAction(id, action, successMsg) {
  const res = await fetch(`/api/appointments/${id}/${action}`, { method: "POST" });
  const data = await res.json();
  if (!res.ok) {
    setBanner("error", data.message || "操作失敗");
    return;
  }
  setBanner("ok", successMsg);
  await refreshAll(true);
}

async function loadSchedules() {
  const dateVal = document.getElementById("schedFilterDate").value;
  const therapistVal = document.getElementById("schedFilterTherapist").value;
  const params = new URLSearchParams();
  if (dateVal) params.set("work_date", dateVal);
  if (therapistVal) params.set("therapist_id", therapistVal);

  const queryStr = params.toString();
  const res = await fetch(queryStr ? `/api/schedules?${queryStr}` : "/api/schedules");
  const data = await res.json();
  const grid = document.getElementById("scheduleCards");
  grid.innerHTML = "";

  for (const s of data.items || []) {
    const card = document.createElement("div");
    card.className = "slot-card";

    const top = document.createElement("div");
    top.className = "slot-top";

    const timeEl = document.createElement("span");
    timeEl.className = "slot-time";
    timeEl.textContent = s.time_slot;

    const badge = document.createElement("span");
    badge.className = s.is_booked ? "badge booked" : "badge open";
    badge.textContent = s.is_booked ? "已預約佔用" : "可預約";
    top.append(timeEl, badge);

    const dateEl = document.createElement("div");
    dateEl.className = "slot-date";
    dateEl.textContent = `日期：${s.work_date}`;

    const whoEl = document.createElement("div");
    whoEl.className = "slot-who";
    whoEl.textContent = s.therapist_name;

    const specEl = document.createElement("div");
    specEl.className = "slot-spec";
    specEl.textContent = s.specialty;

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = s.is_booked ? "" : "primary";
    btn.textContent = s.is_booked ? "時段已佔用" : reschedulingAppt ? "改期至此段" : "帶入預約此段";
    btn.disabled = Boolean(s.is_booked);
    btn.onclick = () => pickScheduleSlot(s);

    card.append(top, dateEl, whoEl, specEl, btn);
    grid.appendChild(card);
  }
}

function clearScheduleFilters() {
  document.getElementById("schedFilterDate").value = "";
  document.getElementById("schedFilterTherapist").value = "";
  loadSchedules();
}

async function submitSchedule() {
  const payload = {
    therapist_id: Number(document.getElementById("schedTherapist").value),
    work_date: document.getElementById("schedDate").value,
    time_slot: document.getElementById("schedSlot").value,
  };
  const res = await fetch("/api/schedules", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) {
    setBanner("error", data.message || "新增班表失敗");
    return;
  }
  document.getElementById("schedSlot").value = "";
  setBanner("ok", `已新增班表：${data.item.therapist_name} ${data.item.work_date} ${data.item.time_slot}`);
  await loadSchedules();
}

async function loadOrders() {
  const res = await fetch("/api/orders");
  const data = await res.json();
  window.latestOrders = data.items || [];
  const tbody = document.getElementById("orderBody");
  tbody.innerHTML = "";

  for (const o of window.latestOrders) {
    const tr = document.createElement("tr");
    const isPending = o.status === "pending";
    if (!isPending) {
      tr.classList.add("row-muted");
    }

    const cells = [
      o.id,
      `${o.customer_name} (${o.customer_phone})`,
      o.product_name,
      o.quantity,
      `$${o.total_price}`,
    ];
    for (const c of cells) {
      const td = document.createElement("td");
      td.textContent = c;
      tr.appendChild(td);
    }

    const tdSt = document.createElement("td");
    tdSt.appendChild(statusBadge(o.status));
    tr.appendChild(tdSt);

    const tdAct = document.createElement("td");
    if (isPending) {
      const pickBtn = document.createElement("button");
      pickBtn.type = "button";
      pickBtn.className = "action-btn";
      pickBtn.textContent = "已取貨";
      pickBtn.onclick = () => orderAction(o.id, "pickup", "訂單已標記為已取貨");

      const canBtn = document.createElement("button");
      canBtn.type = "button";
      canBtn.className = "action-btn";
      canBtn.textContent = "取消";
      canBtn.onclick = () => orderAction(o.id, "cancel", "訂單已取消並回補庫存");

      tdAct.append(pickBtn, canBtn);
    } else {
      tdAct.textContent = "已結案";
    }
    tr.appendChild(tdAct);
    tbody.appendChild(tr);
  }
}

async function submitOrder() {
  const payload = {
    product_id: Number(document.getElementById("orderProduct").value),
    quantity: Number(document.getElementById("orderQty").value),
    customer_name: document.getElementById("orderName").value,
    customer_phone: document.getElementById("orderPhone").value,
  };
  const res = await fetch("/api/orders", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) {
    setBanner("error", data.message || "下單失敗");
    return;
  }
  document.getElementById("orderName").value = "";
  document.getElementById("orderPhone").value = "";
  setBanner("ok", `已成立訂單 #${data.item.id}（總金額 $${data.item.total_price}）`);
  await refreshAll(true);
}

async function orderAction(id, action, msg) {
  const res = await fetch(`/api/orders/${id}/${action}`, { method: "POST" });
  const data = await res.json();
  if (!res.ok) {
    setBanner("error", data.message || "操作失敗");
    return;
  }
  setBanner("ok", msg);
  await refreshAll(true);
}

async function refreshAll(keepBanner = false) {
  await Promise.all([loadOverview(), loadAppointments(), loadSchedules(), loadOrders()]);
  if (!keepBanner) setBanner("info", "已同步禾新物理治療所最新資料");
}

function exportOrdersCsv() {
  const rowsData = Array.isArray(window.latestOrders) ? window.latestOrders : [];
  if (!rowsData.length) {
    setBanner("info", "目前沒有可匯出的訂單");
    return;
  }
  const headers = ["訂單編號", "客戶姓名", "聯絡電話", "副產品名稱", "數量", "總金額", "狀態"];
  const esc = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const lines = [
    headers.map(esc).join(","),
    ...rowsData.map((o) =>
      [o.id, o.customer_name, o.customer_phone, o.product_name, o.quantity, o.total_price, o.status]
        .map(esc)
        .join(",")
    ),
  ];
  const blob = new Blob(["\uFEFF" + lines.join("\r\n")], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "hexin-orders.csv";
  a.click();
  URL.revokeObjectURL(url);
  setBanner("ok", "已匯出訂單 CSV");
}

refreshAll();