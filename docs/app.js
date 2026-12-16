/* Mawid (موعد) Static Demo App for GitHub Pages (localStorage persistence) */
(function () {
  const STORAGE_KEY = "mawid_demo_state_v2";
  const DEMO_PASS = "Mawid@2026";
  const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

  function pad(n) { return String(n).padStart(2, "0"); }
  function fmtDate(d) { return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; }
  function addDays(d, days) { const c = new Date(d); c.setDate(c.getDate() + days); return c; }
  function jsToPyWeekday(jsDay) { return (jsDay + 6) % 7; } // 0=Mon..6=Sun
  function esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
  }
  function addMinutes(hhmm, mins) {
    const [h, m] = hhmm.split(":").map(Number);
    const t = h * 60 + m + mins;
    return `${pad(Math.floor(t / 60))}:${pad(t % 60)}`;
  }
  function slotStarts(win) {
    const res = [];
    let cur = win.start_time;
    while (addMinutes(cur, win.slot_minutes) <= win.end_time) {
      res.push(cur);
      cur = addMinutes(cur, win.slot_minutes);
    }
    return res;
  }

  function createSeedState() {
    const today = new Date();
    const todayStr = fmtDate(today);
    const nextSunOffset = (7 - today.getDay()) % 7 || 7;
    const nextSun = fmtDate(addDays(today, nextSunOffset));
    const nextTueOffset = (2 - today.getDay() + 7) % 7 || 7;
    const nextTue = fmtDate(addDays(today, nextTueOffset));

    const departments = [
      { id: 1, name: "Computer Science" },
      { id: 2, name: "Information Systems" },
      { id: 3, name: "Software Engineering" },
    ];
    const courses = [
      { id: 1, code: "CS3809", title: "Software Systems Implementation", department_id: 1 },
      { id: 2, code: "CS3701", title: "Database Systems", department_id: 1 },
      { id: 3, code: "CS2301", title: "Data Structures", department_id: 1 },
      { id: 4, code: "CS3111", title: "Design and Analysis of Algorithms", department_id: 1 },
      { id: 5, code: "IS2201", title: "Systems Analysis and Design", department_id: 2 },
      { id: 6, code: "SE3402", title: "Software Testing and Quality", department_id: 3 },
    ];
    const users = [
      { id: 1, uid: "Example06", full_name: "Dr. Saeed Al-Harbi", email: "example06@example.edu", role: "faculty", department_id: 1, is_active: true, password: DEMO_PASS, title: "Assistant Professor", office: "Building C - Room 2.14", auto_confirm: false, course_ids: [1, 2] },
      { id: 2, uid: "Example07", full_name: "Dr. Fahad Al-Otaibi", email: "example07@example.edu", role: "faculty", department_id: 1, is_active: true, password: DEMO_PASS, title: "Associate Professor", office: "Building C - Room 3.02", auto_confirm: false, course_ids: [3, 4] },
      { id: 3, uid: "Example08", full_name: "Dr. Majed Al-Qurashi", email: "example08@example.edu", role: "faculty", department_id: 2, is_active: true, password: DEMO_PASS, title: "Assistant Professor", office: "Building D - Room 1.20", auto_confirm: true, course_ids: [5, 2] },
      { id: 4, uid: "Example09", full_name: "Dr. Hani Al-Ghamdi", email: "example09@example.edu", role: "faculty", department_id: 3, is_active: true, password: DEMO_PASS, title: "Professor", office: "Building C - Room 4.11", auto_confirm: false, course_ids: [6, 1] },
      { id: 5, uid: "Example01", full_name: "Khalid Al-Shehri", email: "example01@example.edu", role: "student", department_id: 1, is_active: true, password: DEMO_PASS },
      { id: 6, uid: "Example02", full_name: "Abdullah Al-Malki", email: "example02@example.edu", role: "student", department_id: 1, is_active: true, password: DEMO_PASS },
      { id: 7, uid: "Example03", full_name: "Turki Al-Zahrani", email: "example03@example.edu", role: "student", department_id: 1, is_active: true, password: DEMO_PASS },
      { id: 8, uid: "Example04", full_name: "Nawaf Al-Juhani", email: "example04@example.edu", role: "student", department_id: 1, is_active: true, password: DEMO_PASS },
      { id: 9, uid: "Example05", full_name: "Yousef Al-Harthi", email: "example05@example.edu", role: "student", department_id: 1, is_active: true, password: DEMO_PASS },
      { id: 10, uid: "Example10", full_name: "Eng. Yasser Al-Sulami (Coordinator)", email: "example10@example.edu", role: "admin", department_id: 1, is_active: true, password: DEMO_PASS },
    ];
    const availability = [
      { id: 1, faculty_id: 1, weekday: 6, start_time: "10:00", end_time: "12:00", slot_minutes: 15, location: "Building C - Room 2.14" },
      { id: 2, faculty_id: 1, weekday: 1, start_time: "10:00", end_time: "11:00", slot_minutes: 15, location: "Building C - Room 2.14" },
      { id: 3, faculty_id: 2, weekday: 0, start_time: "09:00", end_time: "10:30", slot_minutes: 15, location: "Building C - Room 3.02" },
      { id: 4, faculty_id: 2, weekday: 2, start_time: "12:00", end_time: "13:00", slot_minutes: 20, location: "Building C - Room 3.02" },
      { id: 5, faculty_id: 3, weekday: 6, start_time: "13:00", end_time: "14:00", slot_minutes: 15, location: "Building D - Room 1.20" },
      { id: 6, faculty_id: 3, weekday: 3, start_time: "09:00", end_time: "10:00", slot_minutes: 15, location: "Building D - Room 1.20" },
      { id: 7, faculty_id: 4, weekday: 1, start_time: "12:00", end_time: "13:30", slot_minutes: 15, location: "Building C - Room 4.11" },
    ];
    const appointments = [
      { id: 1, student_id: 6, faculty_id: 1, course_id: 1, date: todayStr, start_time: "10:00", end_time: "10:15", reason: "Questions about the ER diagram", status: "confirmed" },
      { id: 2, student_id: 7, faculty_id: 1, course_id: 1, date: todayStr, start_time: "10:15", end_time: "10:30", reason: "Review my test cases", status: "pending" },
      { id: 3, student_id: 5, faculty_id: 1, course_id: 1, date: nextSun, start_time: "10:00", end_time: "10:15", reason: "Clarify sprint report requirements", status: "confirmed" },
      { id: 4, student_id: 8, faculty_id: 3, course_id: 5, date: nextSun, start_time: "13:15", end_time: "13:30", reason: "Discuss project idea", status: "confirmed" },
      { id: 5, student_id: 5, faculty_id: 4, course_id: 6, date: nextTue, start_time: "12:00", end_time: "12:15", reason: "Feedback on mockups", status: "pending" },
      { id: 6, student_id: 6, faculty_id: 1, course_id: 2, date: fmtDate(addDays(today, -5)), start_time: "10:00", end_time: "10:15", reason: "Help with SQL joins", status: "completed" },
      { id: 7, student_id: 9, faculty_id: 2, course_id: 3, date: fmtDate(addDays(today, -3)), start_time: "09:00", end_time: "09:15", reason: "Ask about midterm grade", status: "no_show" },
    ];
    const notifications = [
      { id: 1, user_id: 5, message: "Dr. Saeed Al-Harbi confirmed your appointment on " + nextSun + " at 10:00.", is_read: false, created_at: todayStr + " 08:30" },
      { id: 2, user_id: 1, message: "New booking request from Turki Al-Zahrani for " + todayStr + " at 10:15.", is_read: false, created_at: todayStr + " 08:45" },
    ];
    return {
      nextId: 100,
      currentUserId: null,
      departments,
      courses,
      users,
      availability,
      blocked_dates: [],
      appointments,
      waitlist: [],
      notifications,
    };
  }

  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) return JSON.parse(raw);
    } catch (_) {}
    const s = createSeedState();
    saveState(s);
    return s;
  }
  function saveState(s) { localStorage.setItem(STORAGE_KEY, JSON.stringify(s)); }

  let state = loadState();
  let route = { page: "dashboard", params: {} };
  let flash = null;

  function setFlash(kind, msg) { flash = { kind, msg }; }
  function currentUser() { return state.users.find(u => u.id === state.currentUserId) || null; }
  function userById(id) { return state.users.find(u => u.id === Number(id)); }
  function deptName(id) { return (state.departments.find(d => d.id === Number(id)) || {}).name || "—"; }
  function courseById(id) { return state.courses.find(c => c.id === Number(id)); }
  function addNotice(userId, msg) {
    state.notifications.unshift({
      id: ++state.nextId,
      user_id: userId,
      message: msg,
      is_read: false,
      created_at: new Date().toISOString().slice(0, 16).replace("T", " "),
    });
  }

  function generateSlots(facultyId) {
    const today = new Date();
    const wins = state.availability.filter(a => a.faculty_id === facultyId);
    const blocked = new Set(state.blocked_dates.filter(b => b.faculty_id === facultyId).map(b => b.date));
    const days = [];
    for (let i = 0; i < 14; i++) {
      const d = addDays(today, i);
      const ds = fmtDate(d);
      if (blocked.has(ds)) continue;
      const pyWd = jsToPyWeekday(d.getDay());
      const dayWins = wins.filter(w => w.weekday === pyWd);
      if (!dayWins.length) continue;
      const slots = [];
      for (const w of dayWins) {
        for (const st of slotStarts(w)) {
          const en = addMinutes(st, w.slot_minutes);
          const existing = state.appointments.find(a =>
            a.faculty_id === facultyId && a.date === ds && a.start_time === st &&
            (a.status === "pending" || a.status === "confirmed")
          );
          slots.push({
            start: st,
            end: en,
            location: w.location,
            taken: Boolean(existing),
            mine: Boolean(existing && state.currentUserId && existing.student_id === state.currentUserId),
          });
        }
      }
      slots.sort((a, b) => a.start.localeCompare(b.start));
      days.push({ date: ds, weekday: WEEKDAYS[pyWd], slots });
    }
    return days;
  }

  function nav(page, params = {}) {
    route = { page, params };
    render();
    window.scrollTo(0, 0);
  }

  function downloadICS(apptId) {
    const a = state.appointments.find(x => x.id === Number(apptId));
    if (!a) return;
    const fac = userById(a.faculty_id);
    const dtStart = a.date.replace(/-/g, "") + "T" + a.start_time.replace(":", "") + "00";
    const dtEnd = a.date.replace(/-/g, "") + "T" + a.end_time.replace(":", "") + "00";
    const ics = [
      "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Mawid//Office Hours//EN",
      "BEGIN:VEVENT",
      `UID:mawid-${a.id}@example.edu`,
      `DTSTART:${dtStart}`,
      `DTEND:${dtEnd}`,
      `SUMMARY:Office Hours with ${fac ? fac.full_name : "Faculty"}`,
      `DESCRIPTION:${a.reason}`,
      `LOCATION:${fac && fac.office ? fac.office : "Campus Office"}`,
      "END:VEVENT", "END:VCALENDAR"
    ].join("\r\n");
    const blob = new Blob([ics], { type: "text/calendar;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `mawid-appointment-${a.id}.ics`;
    link.click();
    URL.revokeObjectURL(url);
  }

  function renderThemeToggle(extraCls = "") {
    return `
      <button type="button" class="theme-toggle${extraCls ? " " + extraCls : ""}" id="themeToggleBtn" aria-label="Toggle dark mode" aria-pressed="false" title="Toggle dark mode">
        <span class="theme-icon" aria-hidden="true">
          <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <mask id="mawid-moon-mask">
              <rect x="0" y="0" width="24" height="24" fill="white"></rect>
              <circle class="moon-cut" cx="12" cy="12" r="5" fill="black"></circle>
            </mask>
            <circle class="sun-core" cx="12" cy="12" r="5" fill="currentColor" stroke="none" mask="url(#mawid-moon-mask)"></circle>
            <g class="sun-rays">
              <line x1="12" y1="1.5" x2="12" y2="3.5"></line><line x1="12" y1="20.5" x2="12" y2="22.5"></line>
              <line x1="4.57" y1="4.57" x2="5.98" y2="5.98"></line><line x1="18.02" y1="18.02" x2="19.43" y2="19.43"></line>
              <line x1="1.5" y1="12" x2="3.5" y2="12"></line><line x1="20.5" y1="12" x2="22.5" y2="12"></line>
              <line x1="4.57" y1="19.43" x2="5.98" y2="18.02"></line><line x1="18.02" y1="5.98" x2="19.43" y2="4.57"></line>
            </g>
            <g class="moon-stars" fill="currentColor" stroke="none">
              <circle cx="19" cy="5" r="1.1"></circle><circle cx="21" cy="9.5" r="0.85"></circle>
            </g>
          </svg>
        </span>
        <span class="theme-label">Dark</span>
      </button>`;
  }

  function renderHeader(u) {
    const unread = state.notifications.filter(n => n.user_id === u.id && !n.is_read).length;
    let links = "";
    if (u.role === "student") {
      links = `
        <a data-nav="dashboard" class="${route.page === "dashboard" ? "active" : ""}">Dashboard</a>
        <a data-nav="search" class="${["search", "faculty", "book"].includes(route.page) ? "active" : ""}">Find Faculty</a>
        <a data-nav="appointments" class="${route.page === "appointments" ? "active" : ""}">My Appointments</a>`;
    } else if (u.role === "faculty") {
      links = `
        <a data-nav="dashboard" class="${route.page === "dashboard" ? "active" : ""}">Today</a>
        <a data-nav="appointments" class="${route.page === "appointments" ? "active" : ""}">Appointments</a>
        <a data-nav="availability" class="${route.page === "availability" ? "active" : ""}">Office Hours</a>
        <a data-nav="blocked" class="${route.page === "blocked" ? "active" : ""}">Unavailable Dates</a>`;
    } else {
      links = `
        <a data-nav="dashboard" class="${route.page === "dashboard" ? "active" : ""}">Overview</a>
        <a data-nav="users" class="${route.page === "users" ? "active" : ""}">Users</a>
        <a data-nav="courses" class="${route.page === "courses" ? "active" : ""}">Courses</a>
        <a data-nav="reports" class="${route.page === "reports" ? "active" : ""}">Reports</a>`;
    }
    return `
      <header class="top"><div class="bar">
        <a class="brand" data-nav="dashboard"><span class="logo">🗓</span><span>Mawid <small>موعد · Office Hours</small></span></a>
        <nav class="main">${links}</nav>
        <div class="who">
          ${renderThemeToggle()}
          <a class="bell" data-nav="notifications" title="Notifications">🔔${unread ? `<span class="count">${unread}</span>` : ""}</a>
          <span>${esc(u.full_name)}</span><span class="role">${esc(u.role)}</span>
          <button class="logout" id="logoutBtn">Log out</button>
        </div>
      </div></header>`;
  }

  function renderLogin() {
    return `
      <div class="login-wrap">
        ${renderThemeToggle("theme-floating")}
        <div class="login-side">
          <div class="brand" style="font-size:26px"><span class="logo">🗓</span> Mawid · موعد</div>
          <h1>Office hours, without the guesswork.</h1>
          <p>Find your instructor, see their real availability and book a time slot in seconds. Interactive browser demo powered by static web storage.</p>
        </div>
        <div class="login-box">
          <div class="card">
            <h2>Sign in</h2>
            <p class="sub">Use a demo university ID and password.</p>
            ${flash ? `<div class="flash ${flash.kind}">${esc(flash.msg)}</div>` : ""}
            <form id="loginForm" class="stack" autocomplete="off">
              <label for="uid">University ID</label>
              <input id="uid" name="uid" required maxlength="20" placeholder="e.g. Example01" value="${esc(route.params.uid || "")}">
              <label for="pw">Password</label>
              <input id="pw" name="pw" type="password" required maxlength="128" value="${DEMO_PASS}">
              <p><button class="btn" style="width:100%;margin-top:14px" type="submit">Log in</button></p>
            </form>
            <p class="note">Quick demo login (password <code>Mawid@2026</code>):</p>
            <div class="quick-demo">
              <button class="btn small ghost" data-quick="Example01">Student (Example01)</button>
              <button class="btn small ghost" data-quick="Example06">Faculty (Example06)</button>
              <button class="btn small ghost" data-quick="Example10">Admin (Example10)</button>
              <button class="btn small danger" id="resetDemoBtn">Reset Demo</button>
            </div>
          </div>
        </div>
      </div>`;
  }

  function renderStudent(u) {
    const todayStr = fmtDate(new Date());
    if (route.page === "dashboard") {
      const upcoming = state.appointments
        .filter(a => a.student_id === u.id && a.date >= todayStr && (a.status === "pending" || a.status === "confirmed"))
        .sort((a, b) => (a.date + a.start_time).localeCompare(b.date + b.start_time));
      const notes = state.notifications.filter(n => n.user_id === u.id).slice(0, 5);
      return `
        <h1>Welcome, ${esc(u.full_name.split(" ")[0])} 👋</h1>
        <p class="sub">Find an instructor and book an office-hour slot.</p>
        <div class="grid two">
          <div class="card">
            <h2>Quick search</h2>
            <form id="quickSearchForm" class="row">
              <input name="q" placeholder="Faculty name, course code or course title">
              <select name="department"><option value="">All departments</option>${state.departments.map(d => `<option value="${d.id}">${esc(d.name)}</option>`).join("")}</select>
              <button class="btn">Search</button>
            </form>
            <h2 style="margin-top:22px">Upcoming appointments</h2>
            <table><tr><th>Date</th><th>Time</th><th>Faculty</th><th>Course</th><th>Status</th></tr>
              ${upcoming.length ? upcoming.map(a => {
                const fac = userById(a.faculty_id);
                const c = courseById(a.course_id);
                return `<tr><td>${a.date}</td><td>${a.start_time}–${a.end_time}</td><td>${esc(fac ? fac.full_name : "")}</td><td>${c ? esc(c.code) : "—"}</td><td><span class="badge b-${a.status}">${a.status.replace("_", " ")}</span></td></tr>`;
              }).join("") : `<tr><td colspan="5" class="empty">No upcoming appointments.</td></tr>`}
            </table>
          </div>
          <div class="card">
            <h2>Latest notifications</h2>
            ${notes.length ? notes.map(n => `<div class="notice-item ${n.is_read ? "" : "unread"}"><span class="dot"></span><div>${esc(n.message)}<div class="note">${esc(n.created_at)}</div></div></div>`).join("") : `<p class="empty">You're all caught up.</p>`}
          </div>
        </div>`;
    }
    if (route.page === "search") {
      const q = (route.params.q || "").trim().toLowerCase();
      const dep = route.params.department ? Number(route.params.department) : null;
      const cid = route.params.course ? Number(route.params.course) : null;
      const faculty = state.users.filter(x => x.role === "faculty" && x.is_active).filter(f => {
        if (dep && f.department_id !== dep) return false;
        if (cid && !(f.course_ids || []).includes(cid)) return false;
        if (q) {
          const fc = (f.course_ids || []).map(courseById).filter(Boolean);
          const hay = [f.full_name, deptName(f.department_id), ...fc.map(c => c.code + " " + c.title)].join(" ").toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });
      return `
        <h1>Find a faculty member</h1>
        <p class="sub">Search by name, course code or course title, or filter by department and course.</p>
        <div class="card" style="margin-bottom:18px">
          <form id="searchForm" class="row">
            <div><label class="note">Keyword</label><input name="q" value="${esc(route.params.q || "")}" placeholder="e.g. Saeed, CS3809, Database"></div>
            <div><label class="note">Department</label><select name="department"><option value="">All departments</option>${state.departments.map(d => `<option value="${d.id}" ${dep === d.id ? "selected" : ""}>${esc(d.name)}</option>`).join("")}</select></div>
            <div><label class="note">Course</label><select name="course"><option value="">All courses</option>${state.courses.map(c => `<option value="${c.id}" ${cid === c.id ? "selected" : ""}>${esc(c.code)} – ${esc(c.title)}</option>`).join("")}</select></div>
            <button class="btn">Search</button>
          </form>
        </div>
        <div class="card">
          <h2>${faculty.length} result(s)</h2>
          ${faculty.length ? faculty.map(f => `
            <div class="fac">
              <div class="row" style="align-items:center;flex:1">
                <div class="avatar" style="flex:0 0 44px">${esc(f.full_name.replace("Dr. ", "")[0])}</div>
                <div style="flex:1"><b>${esc(f.full_name)}</b> <span class="muted">· ${esc(f.title || "")}</span>
                  <div class="note">${esc(deptName(f.department_id))} · ${esc(f.office || "")}</div>
                  <div class="chips">${(f.course_ids || []).map(id => { const c = courseById(id); return c ? `<span>${esc(c.code)}</span>` : ""; }).join("")}</div>
                </div>
              </div>
              <a class="btn ghost" data-fac="${f.id}">View office hours →</a>
            </div>`).join("") : `<p class="empty">No faculty member matches your search.</p>`}
        </div>`;
    }
    if (route.page === "faculty") {
      const f = userById(route.params.id);
      if (!f) return `<div class="card"><p class="empty">Faculty not found.</p></div>`;
      const days = generateSlots(f.id);
      return `
        <p><a data-nav="search">← Back to search</a></p>
        <div class="card" style="margin-bottom:18px">
          <div class="row" style="align-items:center">
            <div class="avatar" style="flex:0 0 50px;width:50px;height:50px">${esc(f.full_name.replace("Dr. ", "")[0])}</div>
            <div><h1 style="margin:0">${esc(f.full_name)}</h1><div class="muted">${esc(f.title)} · ${esc(deptName(f.department_id))} · ${esc(f.office)}</div>
            <div class="note">${f.auto_confirm ? "Instant confirmation" : "Requires faculty confirmation"}</div></div>
          </div>
        </div>
        <div class="card">
          <h2>Available office hours (next 14 days)</h2>
          ${days.length ? days.map(d => `
            <div class="day"><h3>${d.weekday} · ${d.date}</h3><div class="slots">
              ${d.slots.map(s => s.mine
                ? `<span class="slot mine">${s.start} (Your booking)</span>`
                : s.taken
                  ? `<span class="slot taken">${s.start} (Taken) <button data-waitlist="${f.id}|${d.date}|${s.start}">Waitlist</button></span>`
                  : `<a class="slot" data-book="${f.id}|${d.date}|${s.start}|${s.end}">${s.start}</a>`).join("")}
            </div></div>`).join("") : `<p class="empty">No upcoming office hours available.</p>`}
        </div>`;
    }
    if (route.page === "book") {
      const f = userById(route.params.facultyId);
      const fc = (f.course_ids || []).map(courseById).filter(Boolean);
      return `
        <p><a data-fac="${f.id}">← Back to ${esc(f.full_name)}</a></p>
        <div class="card" style="max-width:560px">
          <h1>Confirm booking</h1>
          <p class="sub">${esc(f.full_name)} · ${route.params.date} at ${route.params.start}–${route.params.end}</p>
          <form id="bookForm" class="stack">
            <label>Course (optional)</label>
            <select name="course_id"><option value="">General advising</option>${fc.map(c => `<option value="${c.id}">${esc(c.code)} – ${esc(c.title)}</option>`).join("")}</select>
            <label>Reason for meeting</label>
            <textarea name="reason" required minlength="5" placeholder="Briefly describe what you'd like to discuss..."></textarea>
            <p><button class="btn" type="submit">Book appointment</button></p>
          </form>
        </div>`;
    }
    if (route.page === "appointments") {
      const list = state.appointments.filter(a => a.student_id === u.id).sort((a, b) => (b.date + b.start_time).localeCompare(a.date + a.start_time));
      return `
        <h1>My appointments</h1>
        <p class="sub">Manage your scheduled office-hour visits.</p>
        <div class="card">
          <table><tr><th>Date</th><th>Time</th><th>Faculty</th><th>Course</th><th>Reason</th><th>Status</th><th></th></tr>
            ${list.length ? list.map(a => {
              const fac = userById(a.faculty_id);
              const c = courseById(a.course_id);
              const canCancel = a.status === "pending" || a.status === "confirmed";
              return `<tr>
                <td>${a.date}</td><td>${a.start_time}–${a.end_time}</td><td>${esc(fac ? fac.full_name : "")}</td>
                <td>${c ? esc(c.code) : "—"}</td><td class="note">${esc(a.reason)}</td>
                <td><span class="badge b-${a.status}">${a.status.replace("_", " ")}</span></td>
                <td style="white-space:nowrap">
                  ${canCancel ? `<button class="btn small ghost" data-ics="${a.id}">.ics</button> <button class="btn small danger" data-cancel="${a.id}">Cancel</button>` : ""}
                </td>
              </tr>`;
            }).join("") : `<tr><td colspan="7" class="empty">No appointments yet.</td></tr>`}
          </table>
        </div>`;
    }
  }

  function renderFaculty(u) {
    const todayStr = fmtDate(new Date());
    const pyWd = jsToPyWeekday(new Date().getDay());
    if (route.page === "dashboard") {
      const agenda = state.appointments.filter(a => a.faculty_id === u.id && a.date === todayStr).sort((a, b) => a.start_time.localeCompare(b.start_time));
      const pending = state.appointments.filter(a => a.faculty_id === u.id && a.status === "pending");
      return `
        <h1>Today's office hours</h1>
        <p class="sub">${WEEKDAYS[pyWd]}, ${todayStr}</p>
        <div class="grid two">
          <div class="card">
            <h2>Agenda</h2>
            <table><tr><th>Time</th><th>Student</th><th>Reason</th><th>Status</th><th></th></tr>
              ${agenda.length ? agenda.map(a => {
                const st = userById(a.student_id);
                return `<tr>
                  <td><b>${a.start_time}</b>–${a.end_time}</td>
                  <td>${esc(st ? st.full_name : "")}<div class="note">${esc(st ? st.uid : "")}</div></td>
                  <td class="note">${esc(a.reason)}</td>
                  <td><span class="badge b-${a.status}">${a.status.replace("_", " ")}</span></td>
                  <td style="white-space:nowrap">${facultyActions(a)}</td>
                </tr>`;
              }).join("") : `<tr><td colspan="5" class="empty">No appointments today.</td></tr>`}
            </table>
          </div>
          <div class="card">
            <h2>Pending requests (${pending.length})</h2>
            ${pending.length ? pending.map(a => {
              const st = userById(a.student_id);
              return `<div class="notice-item"><span class="dot" style="background:var(--gold)"></span><div style="flex:1"><b>${esc(st ? st.full_name : "")}</b> · ${a.date} ${a.start_time}<div class="note">${esc(a.reason)}</div><div style="margin-top:6px">${facultyActions(a)}</div></div></div>`;
            }).join("") : `<p class="empty">No pending requests.</p>`}
          </div>
        </div>`;
    }
    if (route.page === "appointments") {
      const list = state.appointments.filter(a => a.faculty_id === u.id).sort((a, b) => (b.date + b.start_time).localeCompare(a.date + a.start_time));
      return `
        <h1>All appointments</h1>
        <div class="card">
          <table><tr><th>Date</th><th>Time</th><th>Student</th><th>Reason</th><th>Status</th><th></th></tr>
            ${list.map(a => {
              const st = userById(a.student_id);
              return `<tr><td>${a.date}</td><td>${a.start_time}–${a.end_time}</td><td>${esc(st ? st.full_name : "")}</td><td class="note">${esc(a.reason)}</td><td><span class="badge b-${a.status}">${a.status.replace("_", " ")}</span></td><td style="white-space:nowrap">${facultyActions(a)}</td></tr>`;
            }).join("")}
          </table>
        </div>`;
    }
    if (route.page === "availability") {
      const wins = state.availability.filter(w => w.faculty_id === u.id);
      return `
        <h1>Weekly office hours</h1>
        <p class="sub">Auto-confirm new bookings: <b>${u.auto_confirm ? "On" : "Off (manual approval)"}</b> <button class="btn small ghost" id="toggleAutoBtn">Toggle</button></p>
        <div class="grid two">
          <div class="card">
            <h2>Current schedule</h2>
            <table><tr><th>Day</th><th>Time</th><th>Slot</th><th>Location</th><th></th></tr>
              ${wins.map(w => `<tr><td>${WEEKDAYS[w.weekday]}</td><td>${w.start_time}–${w.end_time}</td><td>${w.slot_minutes} min</td><td>${esc(w.location)}</td><td><button class="btn small danger" data-delwin="${w.id}">Remove</button></td></tr>`).join("")}
            </table>
          </div>
          <div class="card">
            <h2>Add window</h2>
            <form id="addWinForm" class="stack">
              <label>Weekday</label>
              <select name="weekday">${[6, 0, 1, 2, 3].map(d => `<option value="${d}">${WEEKDAYS[d]}</option>`).join("")}</select>
              <label>Start time</label><input name="start_time" type="time" value="11:00" required>
              <label>End time</label><input name="end_time" type="time" value="12:00" required>
              <label>Slot minutes</label><select name="slot_minutes"><option>15</option><option>20</option><option>30</option></select>
              <label>Location</label><input name="location" value="${esc(u.office || "Office")}" required>
              <p><button class="btn" type="submit">Add office hours</button></p>
            </form>
          </div>
        </div>`;
    }
    if (route.page === "blocked") {
      const blocked = state.blocked_dates.filter(b => b.faculty_id === u.id);
      return `
        <h1>Unavailable dates</h1>
        <div class="grid two">
          <div class="card">
            <h2>Blocked dates</h2>
            <table><tr><th>Date</th><th>Reason</th><th></th></tr>
              ${blocked.length ? blocked.map(b => `<tr><td>${b.date}</td><td>${esc(b.reason)}</td><td><button class="btn small danger" data-unblock="${b.id}">Unblock</button></td></tr>`).join("") : `<tr><td colspan="3" class="empty">No blocked dates.</td></tr>`}
            </table>
          </div>
          <div class="card">
            <h2>Block a date</h2>
            <form id="blockForm" class="stack">
              <label>Date</label><input name="date" type="date" value="${fmtDate(addDays(new Date(), 1))}" required>
              <label>Reason</label><input name="reason" placeholder="e.g. Department meeting" required>
              <p><button class="btn" type="submit">Block date</button></p>
            </form>
          </div>
        </div>`;
    }
  }

  function facultyActions(a) {
    if (a.status === "pending") {
      return `<button class="btn small" data-fact="${a.id}|confirm">Confirm</button> <button class="btn small danger" data-fact="${a.id}|decline">Decline</button>`;
    }
    if (a.status === "confirmed") {
      return `<button class="btn small ghost" data-fact="${a.id}|complete">Complete</button> <button class="btn small danger" data-fact="${a.id}|no_show">No-show</button>`;
    }
    return "";
  }

  function renderAdmin() {
    const stuCount = state.users.filter(u => u.role === "student" && u.is_active).length;
    const facUsers = state.users.filter(u => u.role === "faculty");
    const total = state.appointments.length;
    if (route.page === "dashboard") {
      return `
        <h1>Department overview</h1>
        <p class="sub">Accounts, courses and office-hours activity.</p>
        <div class="grid four" style="margin-bottom:18px">
          <div class="card stat"><b>${stuCount}</b><span>Active students</span></div>
          <div class="card stat"><b>${facUsers.length}</b><span>Faculty members</span></div>
          <div class="card stat"><b>${state.courses.length}</b><span>Courses</span></div>
          <div class="card stat"><b>${total}</b><span>Appointments recorded</span></div>
        </div>
        <div class="grid two">
          <div class="card"><h2>Bookings per faculty</h2>
            <table><tr><th>Faculty</th><th>Total</th><th>Completed</th><th>No-show rate</th></tr>
              ${facUsers.map(f => {
                const mine = state.appointments.filter(a => a.faculty_id === f.id);
                const comp = mine.filter(a => a.status === "completed").length;
                const ns = mine.filter(a => a.status === "no_show").length;
                const rate = (comp + ns) ? ((100 * ns) / (comp + ns)).toFixed(1) : "0.0";
                return `<tr><td>${esc(f.full_name)}</td><td>${mine.length}</td><td>${comp}</td><td>${rate}%</td></tr>`;
              }).join("")}
            </table>
          </div>
          <div class="card"><h2>Quick actions</h2>
            <p><a class="btn" data-nav="users">Manage users</a> <a class="btn ghost" data-nav="courses">Courses</a></p>
            <p><a class="btn gold" data-nav="reports">Usage reports</a></p>
          </div>
        </div>`;
    }
    if (route.page === "users") {
      return `
        <h1>Users</h1>
        <div class="grid two">
          <div class="card">
            <table><tr><th>ID</th><th>Name</th><th>Role</th><th>Status</th><th></th></tr>
              ${state.users.map(u => `<tr><td>${esc(u.uid)}</td><td>${esc(u.full_name)}<div class="note">${esc(u.email)}</div></td><td>${esc(u.role)}</td><td>${u.is_active ? "Active" : "Disabled"}</td><td>${u.id !== state.currentUserId ? `<button class="btn small ghost" data-toggle-user="${u.id}">${u.is_active ? "Deactivate" : "Activate"}</button>` : ""}</td></tr>`).join("")}
            </table>
          </div>
          <div class="card">
            <h2>Add user</h2>
            <form id="addUserForm" class="stack">
              <label>University ID</label><input name="uid" placeholder="e.g. Example11" required>
              <label>Full name</label><input name="full_name" required>
              <label>Email</label><input name="email" type="email" placeholder="user@example.edu" required>
              <label>Role</label><select name="role"><option value="student">Student</option><option value="faculty">Faculty</option></select>
              <label>Department</label><select name="department_id">${state.departments.map(d => `<option value="${d.id}">${esc(d.name)}</option>`).join("")}</select>
              <p><button class="btn" type="submit">Create user</button></p>
            </form>
          </div>
        </div>`;
    }
    if (route.page === "courses") {
      return `
        <h1>Courses</h1>
        <div class="grid two">
          <div class="card">
            <table><tr><th>Code</th><th>Title</th><th>Department</th></tr>
              ${state.courses.map(c => `<tr><td><b>${esc(c.code)}</b></td><td>${esc(c.title)}</td><td>${esc(deptName(c.department_id))}</td></tr>`).join("")}
            </table>
          </div>
          <div class="card">
            <h2>Add course</h2>
            <form id="addCourseForm" class="stack">
              <label>Course code</label><input name="code" placeholder="e.g. CS4101" required>
              <label>Title</label><input name="title" required>
              <label>Department</label><select name="department_id">${state.departments.map(d => `<option value="${d.id}">${esc(d.name)}</option>`).join("")}</select>
              <p><button class="btn" type="submit">Add course</button></p>
            </form>
          </div>
        </div>`;
    }
    if (route.page === "reports") {
      const statuses = ["pending", "confirmed", "completed", "no_show", "cancelled", "declined"];
      const max = Math.max(1, ...statuses.map(s => state.appointments.filter(a => a.status === s).length));
      return `
        <h1>Usage reports</h1>
        <div class="card bars">
          <h2>Appointments by status</h2>
          ${statuses.map(s => {
            const cnt = state.appointments.filter(a => a.status === s).length;
            return `<div class="bar"><span>${s.replace("_", " ")}</span><div style="width:${Math.round((cnt / max) * 260) + 4}px"></div><em>${cnt}</em></div>`;
          }).join("")}
        </div>`;
    }
  }

  function renderNotifications(u) {
    const notes = state.notifications.filter(n => n.user_id === u.id);
    return `
      <h1>Notifications</h1>
      <p class="sub"><button class="btn small ghost" id="markReadBtn">Mark all as read</button></p>
      <div class="card">
        ${notes.length ? notes.map(n => `<div class="notice-item ${n.is_read ? "" : "unread"}"><span class="dot"></span><div>${esc(n.message)}<div class="note">${esc(n.created_at)}</div></div></div>`).join("") : `<p class="empty">No notifications.</p>`}
      </div>`;
  }

  function render() {
    const u = currentUser();
    const root = document.getElementById("app");
    if (!u) {
      root.innerHTML = renderLogin();
      flash = null;
      bindEvents();
      return;
    }
    let body = "";
    if (route.page === "notifications") body = renderNotifications(u);
    else if (u.role === "student") body = renderStudent(u);
    else if (u.role === "faculty") body = renderFaculty(u);
    else body = renderAdmin();

    root.innerHTML = `
      ${renderHeader(u)}
      <main>
        ${flash ? `<div class="flash ${flash.kind}">${esc(flash.msg)}</div>` : ""}
        ${body}
      </main>
      <footer>Mawid prototype · Interactive GitHub Pages Demo · <a id="resetDemoFooter">Reset demo data</a></footer>`;
    flash = null;
    bindEvents();
  }

  function bindEvents() {
    if (window.MawidTheme) window.MawidTheme.bind();
    document.querySelectorAll("[data-nav]").forEach(el => {
      el.onclick = () => nav(el.getAttribute("data-nav"));
    });
    document.querySelectorAll("[data-fac]").forEach(el => {
      el.onclick = () => nav("faculty", { id: Number(el.getAttribute("data-fac")) });
    });
    document.querySelectorAll("[data-quick]").forEach(el => {
      el.onclick = () => {
        const uid = el.getAttribute("data-quick");
        const u = state.users.find(x => x.uid === uid && x.is_active);
        if (u) { state.currentUserId = u.id; saveState(state); nav("dashboard"); }
      };
    });
    const resetBtn = document.getElementById("resetDemoBtn") || document.getElementById("resetDemoFooter");
    if (resetBtn) {
      resetBtn.onclick = () => {
        state = createSeedState();
        saveState(state);
        setFlash("info", "Demo data reset.");
        nav("dashboard");
      };
    }
    const loginForm = document.getElementById("loginForm");
    if (loginForm) {
      loginForm.onsubmit = e => {
        e.preventDefault();
        const uid = loginForm.uid.value.trim();
        const pw = loginForm.pw.value;
        const u = state.users.find(x => x.uid.toLowerCase() === uid.toLowerCase());
        if (!u || u.password !== pw) {
          setFlash("error", "Invalid university ID or password.");
          nav("login", { uid });
          return;
        }
        if (!u.is_active) {
          setFlash("error", "This account has been deactivated.");
          nav("login", { uid });
          return;
        }
        state.currentUserId = u.id;
        saveState(state);
        nav("dashboard");
      };
    }
    const logoutBtn = document.getElementById("logoutBtn");
    if (logoutBtn) {
      logoutBtn.onclick = () => { state.currentUserId = null; saveState(state); nav("dashboard"); };
    }
    const quickSearch = document.getElementById("quickSearchForm");
    if (quickSearch) {
      quickSearch.onsubmit = e => {
        e.preventDefault();
        nav("search", { q: quickSearch.q.value, department: quickSearch.department.value });
      };
    }
    const searchForm = document.getElementById("searchForm");
    if (searchForm) {
      searchForm.onsubmit = e => {
        e.preventDefault();
        nav("search", { q: searchForm.q.value, department: searchForm.department.value, course: searchForm.course.value });
      };
    }
    document.querySelectorAll("[data-book]").forEach(el => {
      el.onclick = () => {
        const [facultyId, date, start, end] = el.getAttribute("data-book").split("|");
        nav("book", { facultyId: Number(facultyId), date, start, end });
      };
    });
    document.querySelectorAll("[data-waitlist]").forEach(el => {
      el.onclick = () => {
        const [facultyId, date, start] = el.getAttribute("data-waitlist").split("|");
        const u = currentUser();
        const exists = state.waitlist.some(w => w.student_id === u.id && w.faculty_id === Number(facultyId) && w.date === date && w.start_time === start);
        if (exists) {
          setFlash("warning", "You are already on the waitlist for this slot.");
        } else {
          state.waitlist.push({ id: ++state.nextId, student_id: u.id, faculty_id: Number(facultyId), date, start_time: start });
          saveState(state);
          setFlash("success", "Added to waitlist! You will be notified if this slot opens up.");
        }
        render();
      };
    });
    const bookForm = document.getElementById("bookForm");
    if (bookForm) {
      bookForm.onsubmit = e => {
        e.preventDefault();
        const u = currentUser();
        const fac = userById(route.params.facultyId);
        const status = fac.auto_confirm ? "confirmed" : "pending";
        state.appointments.push({
          id: ++state.nextId,
          student_id: u.id,
          faculty_id: fac.id,
          course_id: bookForm.course_id.value ? Number(bookForm.course_id.value) : null,
          date: route.params.date,
          start_time: route.params.start,
          end_time: route.params.end,
          reason: bookForm.reason.value.trim(),
          status,
        });
        addNotice(fac.id, `New booking (${status}) from ${u.full_name} on ${route.params.date} at ${route.params.start}.`);
        saveState(state);
        setFlash("success", status === "confirmed" ? "Appointment confirmed!" : "Booking request sent for approval.");
        nav("appointments");
      };
    }
    document.querySelectorAll("[data-ics]").forEach(el => {
      el.onclick = () => downloadICS(el.getAttribute("data-ics"));
    });
    document.querySelectorAll("[data-cancel]").forEach(el => {
      el.onclick = () => {
        const a = state.appointments.find(x => x.id === Number(el.getAttribute("data-cancel")));
        if (!a) return;
        a.status = "cancelled";
        const waiterIdx = state.waitlist.findIndex(w => w.faculty_id === a.faculty_id && w.date === a.date && w.start_time === a.start_time);
        if (waiterIdx >= 0) {
          const w = state.waitlist.splice(waiterIdx, 1)[0];
          const fac = userById(a.faculty_id);
          state.appointments.push({
            id: ++state.nextId, student_id: w.student_id, faculty_id: a.faculty_id, course_id: null,
            date: a.date, start_time: a.start_time, end_time: a.end_time,
            reason: "Promoted from waitlist", status: fac && fac.auto_confirm ? "confirmed" : "pending",
          });
          addNotice(w.student_id, `Good news! You were promoted from the waitlist for ${a.date} at ${a.start_time}.`);
        }
        saveState(state);
        setFlash("info", "Appointment cancelled.");
        render();
      };
    });
    document.querySelectorAll("[data-fact]").forEach(el => {
      el.onclick = () => {
        const [id, action] = el.getAttribute("data-fact").split("|");
        const a = state.appointments.find(x => x.id === Number(id));
        if (!a) return;
        const map = { confirm: "confirmed", decline: "declined", complete: "completed", no_show: "no_show" };
        a.status = map[action];
        const fac = userById(a.faculty_id);
        addNotice(a.student_id, `${fac ? fac.full_name : "Faculty"} marked your ${a.date} ${a.start_time} appointment as ${a.status.replace("_", " ")}.`);
        saveState(state);
        setFlash("success", `Appointment marked ${a.status.replace("_", " ")}.`);
        render();
      };
    });
    const toggleAuto = document.getElementById("toggleAutoBtn");
    if (toggleAuto) {
      toggleAuto.onclick = () => {
        const u = currentUser();
        u.auto_confirm = !u.auto_confirm;
        saveState(state);
        render();
      };
    }
    const addWinForm = document.getElementById("addWinForm");
    if (addWinForm) {
      addWinForm.onsubmit = e => {
        e.preventDefault();
        const u = currentUser();
        if (addWinForm.start_time.value >= addWinForm.end_time.value) {
          setFlash("error", "End time must be after start time.");
          render();
          return;
        }
        state.availability.push({
          id: ++state.nextId, faculty_id: u.id, weekday: Number(addWinForm.weekday.value),
          start_time: addWinForm.start_time.value, end_time: addWinForm.end_time.value,
          slot_minutes: Number(addWinForm.slot_minutes.value), location: addWinForm.location.value.trim(),
        });
        saveState(state);
        setFlash("success", "Office hours window added.");
        render();
      };
    }
    document.querySelectorAll("[data-delwin]").forEach(el => {
      el.onclick = () => {
        const id = Number(el.getAttribute("data-delwin"));
        state.availability = state.availability.filter(w => w.id !== id);
        saveState(state);
        setFlash("info", "Window removed.");
        render();
      };
    });
    const blockForm = document.getElementById("blockForm");
    if (blockForm) {
      blockForm.onsubmit = e => {
        e.preventDefault();
        const u = currentUser();
        const date = blockForm.date.value;
        const reason = blockForm.reason.value.trim();
        state.blocked_dates.push({ id: ++state.nextId, faculty_id: u.id, date, reason });
        state.appointments.forEach(a => {
          if (a.faculty_id === u.id && a.date === date && (a.status === "pending" || a.status === "confirmed")) {
            a.status = "cancelled";
            addNotice(a.student_id, `${u.full_name} blocked ${date} (${reason}). Your appointment was cancelled.`);
          }
        });
        saveState(state);
        setFlash("success", `Blocked ${date}.`);
        render();
      };
    }
    document.querySelectorAll("[data-unblock]").forEach(el => {
      el.onclick = () => {
        const id = Number(el.getAttribute("data-unblock"));
        state.blocked_dates = state.blocked_dates.filter(b => b.id !== id);
        saveState(state);
        render();
      };
    });
    document.querySelectorAll("[data-toggle-user]").forEach(el => {
      el.onclick = () => {
        const u = userById(el.getAttribute("data-toggle-user"));
        if (u) { u.is_active = !u.is_active; saveState(state); render(); }
      };
    });
    const addUserForm = document.getElementById("addUserForm");
    if (addUserForm) {
      addUserForm.onsubmit = e => {
        e.preventDefault();
        const uid = addUserForm.uid.value.trim();
        if (state.users.some(u => u.uid.toLowerCase() === uid.toLowerCase())) {
          setFlash("error", "University ID already exists.");
          render();
          return;
        }
        state.users.push({
          id: ++state.nextId, uid, full_name: addUserForm.full_name.value.trim(),
          email: addUserForm.email.value.trim(), role: addUserForm.role.value,
          department_id: Number(addUserForm.department_id.value), is_active: true,
          password: DEMO_PASS, title: "Instructor", office: "Campus Office", auto_confirm: false, course_ids: [],
        });
        saveState(state);
        setFlash("success", `User ${uid} created (password: ${DEMO_PASS}).`);
        render();
      };
    }
    const addCourseForm = document.getElementById("addCourseForm");
    if (addCourseForm) {
      addCourseForm.onsubmit = e => {
        e.preventDefault();
        state.courses.push({
          id: ++state.nextId, code: addCourseForm.code.value.trim().toUpperCase(),
          title: addCourseForm.title.value.trim(), department_id: Number(addCourseForm.department_id.value),
        });
        saveState(state);
        setFlash("success", "Course added.");
        render();
      };
    }
    const markRead = document.getElementById("markReadBtn");
    if (markRead) {
      markRead.onclick = () => {
        const u = currentUser();
        state.notifications.forEach(n => { if (n.user_id === u.id) n.is_read = true; });
        saveState(state);
        render();
      };
    }
  }

  render();
})();
