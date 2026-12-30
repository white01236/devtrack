(function () {
  'use strict';

  var state = { projects: [], plans: [], logs: [], design_notes: [], tech_notes: [], milestones: [] };
  var overview = {};
  var tab = 'dashboard';
  var projectFilter = 'all';

  var CAT = { code: '功能实现', design: '设计决策', test: '测试验证', docs: '文档总结', review: '复盘优化', other: '其他' };
  var PRI = { high: '高', medium: '中', low: '低' };
  var PLAN_STATUS = { pending: '待开始', doing: '进行中', done: '已完成', deferred: '已延期' };
  var MS_STATUS = { pending: '待开始', in_progress: '进行中', done: '已完成' };

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }
  function today() {
    var d = new Date();
    var m = String(d.getMonth() + 1).padStart(2, '0');
    var day = String(d.getDate()).padStart(2, '0');
    return d.getFullYear() + '-' + m + '-' + day;
  }
  function pname(pid) {
    if (pid === '*') return '跨项目';
    for (var i = 0; i < state.projects.length; i++) {
      if (state.projects[i].id === pid) return state.projects[i].codename;
    }
    return pid || '—';
  }
  function scoped(items) {
    if (projectFilter === 'all') return items;
    return items.filter(function (x) { return x.project_id === projectFilter || x.project_id === '*'; });
  }
  function byDateDesc(a, b) {
    return String(b.date || '').localeCompare(String(a.date || '')) ||
      String(b.created_at || '').localeCompare(String(a.created_at || ''));
  }
  function tagsHtml(tags) {
    return (tags || []).map(function (t) { return '<span class="tag">' + esc(t) + '</span>'; }).join(' ');
  }

  function getJson(url, options) {
    return fetch(url, options).then(function (r) {
      return r.json().then(function (data) {
        if (!r.ok || !data || typeof data !== 'object') throw new Error(data && data.error ? data.error : 'HTTP ' + r.status);
        return data;
      });
    });
  }
  function postJson(url, method, body) {
    return getJson(url, {
      method: method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body || {})
    });
  }
  function showError(msg) {
    var bar = $('error-bar');
    bar.textContent = msg ? '操作失败：' + msg : '';
    bar.hidden = !msg;
  }
  function toast(msg) {
    var bar = $('error-bar');
    bar.textContent = msg;
    bar.hidden = false;
    bar.style.borderColor = '';
    bar.style.color = '';
    setTimeout(function () { if (bar.textContent === msg) bar.hidden = true; }, 3500);
  }

  function refresh() {
    return getJson('/api/state').then(function (res) {
      state = res.state || state;
      overview = res.overview || {};
      showError('');
      renderAll();
    }).catch(function (err) { showError(err.message); });
  }
  function mutate(url, method, body, successMsg) {
    return postJson(url, method, body).then(function () {
      return refresh();
    }).then(function () {
      if (successMsg) toast(successMsg);
    }).catch(function (err) { showError(err.message); });
  }

  function renderAll() {
    $('today-badge').textContent = overview.today || today();
    $('streak-badge').textContent = '连续 ' + (overview.kpi ? overview.kpi.streak : 0) + ' 天';
    renderProjectSelects();
    renderProjectNav();
    renderDashboard();
    renderPlans();
    renderLogs();
    renderDesign();
    renderTech();
    renderMilestones();
  }

  function renderProjectSelects() {
    var opts = '<option value="*">跨项目 / 通用</option>' + state.projects.map(function (p) {
      return '<option value="' + esc(p.id) + '">' + esc(p.codename) + ' · ' + esc(p.name) + '</option>';
    }).join('');
    document.querySelectorAll('[data-project-select]').forEach(function (sel) {
      var old = sel.value;
      sel.innerHTML = opts;
      if (old) sel.value = old;
    });
    var filter = $('project-filter');
    var cur = filter.value || 'all';
    filter.innerHTML = '<option value="all">全部项目</option>' +
      '<option value="*">仅跨项目</option>' + state.projects.map(function (p) {
        return '<option value="' + esc(p.id) + '">' + esc(p.codename) + ' · ' + esc(p.name) + '</option>';
      }).join('');
    filter.value = cur;
    projectFilter = cur;
  }

  function renderProjectNav() {
    $('project-nav').innerHTML = state.projects.map(function (p) {
      return '<div class="project-nav-item">' +
        '<div class="pn-top"><span><i class="project-dot" style="background:' + esc(p.color) + '"></i>' + esc(p.codename) + '</span>' +
        '<span class="muted">' + esc(p.stage) + '</span></div>' +
        '<div class="pn-sub">' + esc(p.role) + '</div></div>';
    }).join('');
  }

  function renderDashboard() {
    var k = overview.kpi || {};
    var kpis = [
      ['今日计划', (k.today_done || 0) + '/' + (k.today_total || 0), '完成率 ' + (k.today_rate || 0) + '%'],
      ['连续更新', (k.streak || 0) + ' 天', '有日志或完成计划'],
      ['更新日志', k.logs || 0, '累计 ' + (k.minutes || 0) + ' 分钟'],
      ['设计总结', k.design_notes || 0, '架构决策与权衡'],
      ['技术总结', k.tech_notes || 0, '要点 · 验证 · 踩坑'],
      ['里程碑', (k.milestones_done || 0) + '/' + (k.milestones_total || 0), '已验收 / 总数'],
    ];
    $('kpi-grid').innerHTML = kpis.map(function (x) {
      return '<div class="kpi"><div class="k-label">' + x[0] + '</div><div class="k-value">' + x[1] + '</div><div class="k-sub">' + x[2] + '</div></div>';
    }).join('');

    var act = overview.activity || [];
    var max = Math.max.apply(null, act.map(function (d) { return d.logs + d.done_plans; }).concat([1]));
    $('activity-summary').textContent = act.filter(function (d) { return d.active; }).length + ' / ' + act.length + ' 天活跃';
    $('activity-bars').innerHTML = act.map(function (d) {
      var v = d.logs + d.done_plans;
      var h = v ? Math.max(12, Math.round(v / max * 62)) : 4;
      return '<div class="act-col" title="' + esc(d.date) + '：日志 ' + d.logs + ' 条 / 完成计划 ' + d.done_plans + ' 项 / ' + d.minutes + ' 分钟">' +
        '<div class="act-bar ' + (v ? 'on' : '') + '" style="height:' + h + 'px"></div>' +
        '<div class="act-label">' + esc(d.date.slice(5)) + '</div></div>';
    }).join('');

    var pcards = (overview.projects || []).filter(function (x) {
      return projectFilter === 'all' || x.meta.id === projectFilter;
    });
    $('project-cards').innerHTML = pcards.map(function (x) {
      var p = x.meta, s = x.stats;
      return '<div class="pcard">' +
        '<h4><i class="project-dot" style="background:' + esc(p.color) + '"></i>' + esc(p.codename) + ' · ' + esc(p.name) + '</h4>' +
        '<div class="pc-role">' + esc(p.role) + ' ｜ ' + esc(p.stage) + '</div>' +
        '<div class="pc-base">' + esc(p.baseline) + '</div>' +
        '<div class="muted">今日计划 ' + s.today_done + '/' + s.today_total + ' ｜ 计划完成率 ' + s.plan_rate + '%</div>' +
        '<div class="progress-track"><div class="progress-fill" style="width:' + s.plan_rate + '%"></div></div>' +
        '<div class="muted">日志 ' + s.logs + ' ｜ 设计总结 ' + s.design_notes + ' ｜ 技术总结 ' + s.tech_notes + ' ｜ 里程碑 ' + s.milestones_done + '/' + s.milestones_total + '</div>' +
        '<div class="pcard-links"><a href="' + esc(p.repo) + '" target="_blank" rel="noopener">仓库 ↗</a>' +
        '<a href="' + esc(p.site) + '" target="_blank" rel="noopener">GitHub 网站 ↗</a>' +
        '<a href="' + esc(p.live) + '" target="_blank" rel="noopener">在线应用 ↗</a></div></div>';
    }).join('') || '<div class="muted">无匹配项目</div>';

    var todayPlans = scoped(state.plans.filter(function (p) { return p.date === overview.today; }));
    $('today-list').innerHTML = todayPlans.map(function (p) {
      var done = p.status === 'done';
      return '<div class="compact-item"><input type="checkbox" data-toggle-plan="' + esc(p.id) + '" ' + (done ? 'checked' : '') + '>' +
        '<div><div class="ci-title" style="' + (done ? 'text-decoration:line-through;opacity:.6' : '') + '">' + esc(p.title) + '</div>' +
        '<div class="ci-meta">' + esc(pname(p.project_id)) + ' · ' + esc(CAT[p.category] || p.category) + ' · ' + esc(PRI[p.priority] || p.priority) +
        ' · <button class="mini-btn" data-log-plan="' + esc(p.id) + '" type="button">记日志</button></div></div></div>';
    }).join('') || '<div class="muted">今日暂无计划，去「每日更新计划」生成</div>';

    var recent = scoped(state.logs).slice().sort(byDateDesc).slice(0, 6);
    $('recent-logs').innerHTML = recent.map(function (l) {
      return '<div class="compact-item"><div><div class="ci-title">' + esc(l.title) + '</div>' +
        '<div class="ci-meta">' + esc(l.date) + ' · ' + esc(pname(l.project_id)) + ' · ' + (l.minutes || 0) + ' 分钟' +
        (l.commit ? ' · `' + esc(l.commit) + '`' : '') + '</div></div></div>';
    }).join('') || '<div class="muted">暂无日志</div>';

    var ms = scoped(state.milestones.filter(function (m) { return m.status !== 'done'; }))
      .sort(function (a, b) { return String(a.due || '9999').localeCompare(String(b.due || '9999')); }).slice(0, 5);
    $('upcoming-ms').innerHTML = ms.map(function (m) {
      return '<div class="compact-item"><div><div class="ci-title">' + esc(m.title) + '</div>' +
        '<div class="ci-meta">' + esc(pname(m.project_id)) + ' · ' + esc(MS_STATUS[m.status] || m.status) +
        (m.due ? ' · 截止 ' + esc(m.due) : '') + (m.criteria ? ' · 验收：' + esc(m.criteria) : '') + '</div></div></div>';
    }).join('') || '<div class="muted">待推进里程碑已全部完成</div>';
  }

  function renderPlans() {
    var items = scoped(state.plans).slice().sort(function (a, b) {
      return String(b.date || '').localeCompare(String(a.date || '')) ||
        String(a.status === 'done' ? 1 : 0) - String(b.status === 'done' ? 1 : 0);
    });
    $('plan-count').textContent = items.length + ' 条计划';
    $('plan-list').innerHTML = items.map(function (p) {
      return '<div class="entry"><div class="entry-head"><h4>' + esc(p.title) + '</h4>' +
        '<div class="entry-actions">' +
        '<select data-set-status="plans:' + esc(p.id) + '">' +
        Object.keys(PLAN_STATUS).map(function (k) {
          return '<option value="' + k + '" ' + (k === p.status ? 'selected' : '') + '>' + PLAN_STATUS[k] + '</option>';
        }).join('') + '</select>' +
        '<button class="mini-btn danger" data-del="plans:' + esc(p.id) + '" type="button">删除</button></div></div>' +
        '<div class="entry-meta"><span class="tag">' + esc(p.date) + '</span><span class="tag ok">' + esc(pname(p.project_id)) + '</span>' +
        '<span class="tag">' + esc(CAT[p.category] || p.category) + '</span><span class="tag warn">' + esc(PRI[p.priority] || p.priority) + '</span>' +
        (p.carried_from ? '<span class="tag warn">继承自 ' + esc(p.carried_from) + '</span>' : '') + '</div>' +
        (p.expected ? '<div class="entry-kv"><b>预期产出：</b>' + esc(p.expected) + '</div>' : '') +
        '<div class="entry-kv"><button class="mini-btn" data-log-plan="' + esc(p.id) + '" type="button">据此记录更新日志 →</button></div></div>';
    }).join('') || '<div class="muted">暂无计划</div>';

    var sel = $('log-plan-select');
    var old = sel.value;
    var open = state.plans.filter(function (p) { return p.status !== 'done' && p.date <= overview.today; });
    sel.innerHTML = '<option value="">（不关联计划）</option>' + open.map(function (p) {
      return '<option value="' + esc(p.id) + '">' + esc(p.date) + ' · ' + esc(pname(p.project_id)) + ' · ' + esc(p.title) + '</option>';
    }).join('');
    if (old) sel.value = old;
  }

  function renderLogs() {
    var items = scoped(state.logs).slice().sort(byDateDesc);
    $('log-count').textContent = items.length + ' 条日志';
    $('log-list').innerHTML = items.map(function (l) {
      return '<div class="entry"><div class="entry-head"><h4>' + esc(l.title) + '</h4>' +
        '<div class="entry-actions"><button class="mini-btn danger" data-del="logs:' + esc(l.id) + '" type="button">删除</button></div></div>' +
        '<div class="entry-meta"><span class="tag">' + esc(l.date) + '</span><span class="tag ok">' + esc(pname(l.project_id)) + '</span>' +
        '<span class="tag">' + (l.minutes || 0) + ' 分钟</span>' +
        (l.commit ? '<span class="tag warn">commit ' + esc(l.commit) + '</span>' : '') +
        (l.plan_id ? '<span class="tag">关联 ' + esc(l.plan_id) + '</span>' : '') + '</div>' +
        '<div class="entry-body">' + esc(l.summary) + '</div>' +
        (l.problems ? '<div class="entry-kv"><b>遇到问题：</b>' + esc(l.problems) + '</div>' : '') +
        (l.solution ? '<div class="entry-kv"><b>解决方案：</b>' + esc(l.solution) + '</div>' : '') +
        (l.evidence ? '<div class="entry-kv"><b>验证依据：</b>' + esc(l.evidence) + '</div>' : '') + '</div>';
    }).join('') || '<div class="muted">暂无更新日志</div>';
  }

  function renderDesign() {
    var items = scoped(state.design_notes);
    $('design-count').textContent = items.length + ' 篇设计总结';
    $('design-list').innerHTML = items.map(function (d) {
      var cls = d.status === '已落地' ? 'ok' : (d.status === '待验证' ? 'warn' : '');
      return '<div class="entry"><div class="entry-head"><h4>' + esc(d.title) + '</h4>' +
        '<div class="entry-actions"><span class="tag ' + cls + '">' + esc(d.status) + '</span>' +
        '<button class="mini-btn danger" data-del="design_notes:' + esc(d.id) + '" type="button">删除</button></div></div>' +
        '<div class="entry-meta"><span class="tag ok">' + esc(pname(d.project_id)) + '</span>' + tagsHtml(d.tags) + '</div>' +
        '<div class="entry-body"><b>决策：</b>' + esc(d.decision) + '</div>' +
        (d.rationale ? '<div class="entry-kv"><b>理由：</b>' + esc(d.rationale) + '</div>' : '') +
        (d.tradeoff ? '<div class="entry-kv"><b>权衡：</b>' + esc(d.tradeoff) + '</div>' : '') + '</div>';
    }).join('') || '<div class="muted">暂无设计总结</div>';
  }

  function renderTech() {
    var items = scoped(state.tech_notes);
    $('tech-count').textContent = items.length + ' 篇技术总结';
    $('tech-list').innerHTML = items.map(function (t) {
      return '<div class="entry"><div class="entry-head"><h4>' + esc(t.title) + '</h4>' +
        '<div class="entry-actions"><span class="tag ' + (t.verified ? 'ok' : 'warn') + '">' + (t.verified ? '已验证' : '待验证') + '</span>' +
        '<button class="mini-btn danger" data-del="tech_notes:' + esc(t.id) + '" type="button">删除</button></div></div>' +
        '<div class="entry-meta"><span class="tag ok">' + esc(pname(t.project_id)) + '</span>' +
        '<span class="tag">' + esc(t.category || '技术要点') + '</span>' + tagsHtml(t.tags) + '</div>' +
        '<div class="entry-body">' + esc(t.content) + '</div>' +
        (t.verification ? '<div class="entry-kv"><b>验证方式：</b>' + esc(t.verification) + '</div>' : '') + '</div>';
    }).join('') || '<div class="muted">暂无技术总结</div>';
  }

  function renderMilestones() {
    var items = scoped(state.milestones);
    $('ms-count').textContent = items.length + ' 个里程碑';
    $('ms-list').innerHTML = items.map(function (m) {
      return '<div class="entry"><div class="entry-head"><h4>' + esc(m.title) + '</h4>' +
        '<div class="entry-actions"><select data-set-status="milestones:' + esc(m.id) + '">' +
        Object.keys(MS_STATUS).map(function (k) {
          return '<option value="' + k + '" ' + (k === m.status ? 'selected' : '') + '>' + MS_STATUS[k] + '</option>';
        }).join('') + '</select>' +
        '<button class="mini-btn danger" data-del="milestones:' + esc(m.id) + '" type="button">删除</button></div></div>' +
        '<div class="entry-meta"><span class="tag ok">' + esc(pname(m.project_id)) + '</span>' +
        (m.due ? '<span class="tag warn">截止 ' + esc(m.due) + '</span>' : '') + '</div>' +
        (m.criteria ? '<div class="entry-kv"><b>验收标准：</b>' + esc(m.criteria) + '</div>' : '') + '</div>';
    }).join('') || '<div class="muted">暂无里程碑</div>';
  }

  function switchTab(name) {
    tab = name;
    document.querySelectorAll('.nav-item').forEach(function (b) {
      b.classList.toggle('active', b.getAttribute('data-tab') === name);
    });
    document.querySelectorAll('.tab-panel').forEach(function (p) {
      p.classList.toggle('active', p.getAttribute('data-panel') === name);
    });
  }

  function bindForm(id, section, transform) {
    var form = $(id);
    if (!form) return;
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var fd = new FormData(form);
      var body = {};
      fd.forEach(function (v, k) {
        if (k === 'verified') body[k] = true;
        else body[k] = typeof v === 'string' ? v.trim() : v;
      });
      if (section === 'tech_notes' && !body.verified) body.verified = false;
      if (transform) transform(body);
      mutate('/api/items/' + section, 'POST', body, '已保存').then(function () {
        form.reset();
        var dateInput = form.querySelector('input[type="date"]');
        if (dateInput) dateInput.value = today();
      });
    });
  }

  function bindEvents() {
    document.querySelectorAll('.nav-item').forEach(function (b) {
      b.addEventListener('click', function () { switchTab(b.getAttribute('data-tab')); });
    });
    document.querySelectorAll('[data-tab-jump]').forEach(function (b) {
      b.addEventListener('click', function () { switchTab(b.getAttribute('data-tab-jump')); });
    });
    $('project-filter').addEventListener('change', function (e) {
      projectFilter = e.target.value;
      renderAll();
    });
    $('theme-btn').addEventListener('click', function () {
      var cur = document.documentElement.getAttribute('data-theme');
      var next = cur === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      try { localStorage.setItem('devtrack-theme', next); } catch (e) {}
    });

    document.addEventListener('click', function (e) {
      var del = e.target.closest('[data-del]');
      if (del) {
        var parts = del.getAttribute('data-del').split(':');
        if (confirm('确定删除这条记录？')) mutate('/api/items/' + parts[0] + '/' + parts[1], 'DELETE', null, '已删除');
        return;
      }
      var logPlan = e.target.closest('[data-log-plan]');
      if (logPlan) {
        switchTab('logs');
        var form = $('log-form');
        form.querySelector('[name="plan_id"]').value = logPlan.getAttribute('data-log-plan');
        form.querySelector('[name="title"]').focus();
        return;
      }
      var report = e.target.closest('[data-report]');
      if (report) {
        var kind = report.getAttribute('data-report');
        var pid = projectFilter;
        var q = '?project_id=' + encodeURIComponent(pid);
        if (kind === 'daily') q += '&date=' + encodeURIComponent($('plan-date').value || today());
        getJson('/api/report/' + kind + q).then(function (data) {
          $('report-output').value = data.markdown || '';
          $('report-info').textContent = '已生成 ' + kind + ' 报告（' + (data.markdown || '').length + ' 字）';
        }).catch(function (err) { showError(err.message); });
      }
    });

    document.addEventListener('change', function (e) {
      var sel = e.target.closest('[data-set-status]');
      if (sel) {
        var parts = sel.getAttribute('data-set-status').split(':');
        mutate('/api/items/' + parts[0] + '/' + parts[1], 'PATCH', { status: sel.value }, '状态已更新');
      }
      var chk = e.target.closest('[data-toggle-plan]');
      if (chk) {
        mutate('/api/items/plans/' + chk.getAttribute('data-toggle-plan'), 'PATCH',
          { status: chk.checked ? 'done' : 'pending' }, chk.checked ? '计划已完成' : '计划已恢复');
      }
    });

    $('gen-plan-btn').addEventListener('click', function () {
      var date = $('plan-date').value || today();
      postJson('/api/plan/generate', 'POST', { date: date, carry_over: true }).then(function (res) {
        $('gen-result').textContent = '新增 ' + res.created.length + ' 条（继承 ' + res.carried + ' 条），已存在 ' + res.existing + ' 条';
        return refresh();
      }).catch(function (err) { showError(err.message); });
    });
    $('carry-plan-btn').addEventListener('click', function () {
      postJson('/api/plan/carry', 'POST', { date: $('plan-date').value || today() }).then(function (res) {
        $('gen-result').textContent = '继承 ' + res.created.length + ' 条未完成任务';
        return refresh();
      }).catch(function (err) { showError(err.message); });
    });

    bindForm('plan-form', 'plans', function (b) { b.status = 'pending'; });
    bindForm('log-form', 'logs');
    bindForm('design-form', 'design_notes');
    bindForm('tech-form', 'tech_notes', function (b) {
      b.tags = String(b.tags || '').split(/[,，]/).map(function (s) { return s.trim(); }).filter(Boolean);
    });
    bindForm('ms-form', 'milestones');

    $('copy-report').addEventListener('click', function () {
      var text = $('report-output').value;
      if (!text) { toast('请先生成报告'); return; }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () { toast('Markdown 已复制'); });
      } else {
        $('report-output').select();
        document.execCommand('copy');
        toast('Markdown 已复制');
      }
    });
    $('download-report').addEventListener('click', function () {
      download($('report-output').value, 'devtrack-report-' + today() + '.md', 'text/markdown;charset=utf-8');
    });
    $('download-backup').addEventListener('click', function () {
      getJson('/api/state').then(function (res) {
        download(JSON.stringify(res.state, null, 2), 'devtrack-backup-' + today() + '.json', 'application/json;charset=utf-8');
      });
    });
    $('import-backup').addEventListener('change', function (e) {
      var file = e.target.files && e.target.files[0];
      if (!file) return;
      var reader = new FileReader();
      reader.onload = function () {
        try {
          var parsed = JSON.parse(reader.result);
          mutate('/api/import', 'POST', { state: parsed }, '备份已导入');
        } catch (err) { showError('JSON 解析失败：' + err.message); }
      };
      reader.readAsText(file, 'utf-8');
      e.target.value = '';
    });
  }

  function download(text, name, mime) {
    if (!text) { toast('内容为空'); return; }
    var blob = new Blob([text], { type: mime });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = name;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  document.querySelectorAll('input[type="date"]').forEach(function (el) { el.value = today(); });
  bindEvents();
  refresh();
})();
