(function () {
  'use strict';

  var API_PATH = '/api/demo';
  var REFRESH_MS = 3000;
  var FETCH_TIMEOUT_MS = 5000;
  var SENSITIVE_KEY = /(password|passwd|secret|token|credential|authorization|api[_-]?key|private[_-]?key|client[_-]?secret)/i;

  var KEY_LABELS = {
    run_id: 'Run ID',
    branch_id: 'Branch ID',
    anchor_id: 'Anchor ID',
    experiment_id: 'Experiment ID',
    updated_at: 'Updated at',
    created_at: 'Created at',
    started_at: 'Started at',
    finished_at: 'Finished at',
    started: 'Started',
    finished: 'Finished',
    service: 'Service',
    namespace: 'Namespace',
    timestamps: 'Timestamps',
    evidence: 'Evidence',
    utility: 'Utility',
    advantage: 'Advantage',
    error: 'Error',
    status: 'Status',
    mode: 'Mode',
    scenario: 'Scenario',
    before: 'Before',
    after: 'After',
    unchanged: 'Unchanged',
    audit: 'Audit',
    metrics: 'Metrics',
    decision: 'Decision',
    reason: 'Reason',
    best_action: 'Best action',
    method: 'Method',
    job: 'Job',
    pod: 'Pod',
    containers: 'Containers',
    jobs: 'Jobs',
    pods: 'Pods',
    events: 'Events',
    mean_latency_s: 'Mean latency (s)',
    p95_latency_s: 'p95 latency (s)',
    p99_latency_s: 'p99 latency (s)',
    throughput_rps: 'Throughput (req/s)',
    completed_requests: 'Completed requests',
    rejected_requests: 'Rejected requests',
    final_queue: 'Final queue',
    replica_seconds: 'Replica seconds',
    sla_violations: 'SLA violations',
    latency_ms: 'Latency (ms)',
    mean_ms: 'Mean (ms)',
    p95_ms: 'p95 (ms)',
    p99_ms: 'p99 (ms)',
    cpu_ms: 'CPU (ms)',
    decision_ms: 'Decision (ms)'
  };

  var PREFERRED_KEYS = {
    containers: ['name', 'container', 'image', 'state', 'status', 'id', 'ports', 'created', 'started', 'updated'],
    jobs: ['name', 'job', 'status', 'completions', 'succeeded', 'failed', 'active', 'start', 'start_time', 'completion_time', 'completion', 'created'],
    pods: ['name', 'pod', 'phase', 'status', 'ready', 'restarts', 'node', 'namespace', 'start_time', 'created'],
    events: ['timestamp', 'time', 'last_timestamp', 'lastTimestamp', 'type', 'reason', 'object', 'kind', 'name', 'namespace', 'message', 'count'],
    audit: ['timestamp', 'time', 'event', 'result', 'action', 'branch_id', 'correlation_id', 'instance', 'role', 'status']
  };

  var GUIDED_STEPS = [
    { id: 'identity', number: '01', label: 'Confirm run identity', view: 'overview' },
    { id: 'production', number: '02', label: 'Read the actual production observation', view: 'decisions' },
    { id: 'comparison', number: '03', label: 'Compare estimated mirror and alternatives', view: 'comparison' },
    { id: 'advice', number: '04', label: 'Check the advisory decision boundaries', view: 'decisions' },
    { id: 'reliability', number: '05', label: 'Audit evidence and lifecycle events', view: 'reliability' },
    { id: 'infrastructure', number: '06', label: 'Inspect reported infrastructure', view: 'infrastructure' },
    { id: 'research', number: '07', label: 'Review offline SUMO research', view: 'research' }
  ];

  var state = {
    data: null,
    dataAt: null,
    httpStatus: null,
    error: null,
    loading: false,
    lastAttemptAt: null,
    renderedSignature: null,
    view: 'overview'
  };

  var dom = {};

  function isRecord(value) {
    return value !== null && typeof value === 'object' && !Array.isArray(value);
  }

  function has(value) {
    return value !== undefined && value !== null && !(typeof value === 'string' && value.trim() === '');
  }

  function isNode(value) {
    return value !== null && typeof value === 'object' && typeof value.nodeType === 'number' && typeof value.nodeName === 'string';
  }

  function node(tag, className, text) {
    var element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = String(text);
    return element;
  }

  function unavailable(message) {
    return node('p', 'unavailable', message || 'Unavailable');
  }

  function unavailableNode() {
    return node('span', 'unavailable', 'Unavailable');
  }

  function humanize(key) {
    var words = String(key)
      .replace(/([a-z0-9])([A-Z])/g, '$1 $2')
      .replace(/[_-]+/g, ' ')
      .trim()
      .split(/\s+/)
      .filter(Boolean);
    return words.map(function (word, index) {
      var lower = word.toLowerCase();
      if (lower === 'id') return 'ID';
      if (lower === 'api') return 'API';
      if (lower === 'rps') return 'req/s';
      if (lower === 'p95' || lower === 'p99') return lower;
      if (index === 0) return lower.charAt(0).toUpperCase() + lower.slice(1);
      return lower;
    }).join(' ');
  }

  function labelForKey(key) {
    return KEY_LABELS[key] || humanize(key);
  }

  function formatNumber(value) {
    if (typeof value !== 'number' || !Number.isFinite(value)) return 'Unavailable';
    var normalized = Object.is(value, -0) ? 0 : value;
    return new Intl.NumberFormat(undefined, { maximumFractionDigits: 4 }).format(normalized);
  }

  function safeText(value) {
    if (!has(value)) return 'Unavailable';
    if (typeof value === 'number') return formatNumber(value);
    if (typeof value === 'boolean') return String(value);
    if (Array.isArray(value)) {
      return value.length ? value.length + (value.length === 1 ? ' record' : ' records') : 'No records returned';
    }
    if (isRecord(value)) {
      var count = Object.keys(value).length;
      if (!count) return 'No fields returned';
      return count + (count === 1 ? ' field' : ' fields');
    }
    return String(value);
  }

  function summaryText(value) {
    if (!has(value)) return 'Unavailable';
    if (Array.isArray(value)) {
      return value.length ? value.length + (value.length === 1 ? ' entry' : ' entries') : 'No entries returned';
    }
    if (isRecord(value)) {
      var count = Object.keys(value).length;
      if (!count) return 'No fields returned';
      return count + (count === 1 ? ' field' : ' fields');
    }
    return safeText(value);
  }

  function formatTimestamp(value) {
    if (!has(value)) return 'Unavailable';
    if (typeof value !== 'string' && typeof value !== 'number') return safeText(value);
    var date;
    if (typeof value === 'number' && Number.isFinite(value)) {
      date = new Date(Math.abs(value) < 1000000000000 ? value * 1000 : value);
    } else {
      date = new Date(value);
    }
    if (Number.isNaN(date.getTime())) return String(value);
    return date.toLocaleString(undefined, {
      year: 'numeric',
      month: 'short',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit'
    });
  }

  function clockText(value) {
    if (!(value instanceof Date)) {
      if (!has(value)) return 'Unavailable';
      value = new Date(value);
    }
    if (Number.isNaN(value.getTime())) return 'Unavailable';
    return value.toLocaleTimeString(undefined, {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit'
    });
  }

  function statusKind(value) {
    var text = String(value === undefined || value === null ? '' : value).toUpperCase();
    if (!text) return 'neutral';
    if (/(FAIL|ERROR|CRASH|REJECT|DENIED|ABORT|DOWN|UNAVAILABLE|EXHAUSTED|TIMEOUT)/.test(text)) return 'failure';
    if (/(ABSTAIN|HOLD|WARN|PENDING|QUEUED|CREATED|UNKNOWN|STALE|DEGRADED|EMPTY|MISSING)/.test(text)) return 'warning';
    if (/(COMPLETE|COMPLETED|SUCCESS|READY|RUNNING|ACTIVE|OK|PASS|ALLOWED|REPORTED|PREPARED|AVAILABLE|APPLIED|AUTHORIZED|LIVE|AUTHORITATIVE)/.test(text)) return 'success';
    return 'neutral';
  }

  function roleKind(value) {
    var text = String(value === undefined || value === null ? '' : value).toUpperCase();
    if (text.indexOf('PRODUCTION') !== -1) return 'production';
    if (text.indexOf('MIRROR') !== -1) return 'estimate';
    if (text.indexOf('SHADOW') !== -1 || text.indexOf('ALTERNATIVE') !== -1) return 'estimate-alt';
    return 'neutral';
  }

  function badge(text, kind) {
    return node('span', 'badge ' + (kind || 'neutral'), String(text));
  }

  function statusBadge(value) {
    if (!has(value)) return badge('Unavailable', 'warning');
    return badge(String(value), statusKind(value));
  }

  function roleBadge(value) {
    if (!has(value)) return badge('Unavailable', 'warning');
    var raw = String(value).toUpperCase();
    var kind = roleKind(raw);
    var suffix = '';
    if (kind === 'production') suffix = ' · actual';
    else if (kind === 'estimate' || kind === 'estimate-alt') suffix = ' · estimate';
    return badge(raw + suffix, kind);
  }

  function redact(value) {
    if (Array.isArray(value)) return value.map(redact);
    if (isRecord(value)) {
      var copy = {};
      Object.keys(value).forEach(function (key) {
        copy[key] = SENSITIVE_KEY.test(key) ? '[redacted]' : redact(value[key]);
      });
      return copy;
    }
    return value;
  }

  function jsonText(value) {
    try {
      var text = JSON.stringify(redact(value), null, 2);
      return text === undefined ? 'Unavailable' : text;
    } catch (error) {
      return '[unserializable value]';
    }
  }

  function jsonDetails(label, value) {
    var details = node('details', 'inline-json');
    details.append(node('summary', '', label));
    var pre = node('pre');
    pre.textContent = jsonText(value);
    details.append(pre);
    return details;
  }

  function cell(value) {
    if (isNode(value)) return value;
    if (!has(value)) return unavailableNode();
    if (typeof value === 'number') return node('span', 'num', formatNumber(value));
    if (typeof value === 'boolean') return node('span', 'mono', String(value));
    if (Array.isArray(value)) {
      if (!value.length) return node('span', 'empty-note', 'No records returned');
      return jsonDetails('Array · ' + value.length, value);
    }
    if (isRecord(value)) {
      var count = Object.keys(value).length;
      if (!count) return node('span', 'empty-note', 'No fields returned');
      return jsonDetails('Object · ' + count + (count === 1 ? ' field' : ' fields'), value);
    }
    return node('span', '', String(value));
  }

  function renderFacts(container, rows) {
    container.replaceChildren();
    if (!rows || !rows.length) {
      container.append(unavailable());
      return;
    }
    var list = node('dl', 'kv');
    rows.forEach(function (row) {
      var term = node('dt', '', row[0]);
      var detail = node('dd');
      var value = row[1];
      detail.append(isNode(value) ? value : cell(value));
      list.append(term, detail);
    });
    container.append(list);
  }

  function renderKeyValues(container, value) {
    if (!isRecord(value)) {
      container.replaceChildren(unavailable());
      return;
    }
    var keys = Object.keys(value);
    if (!keys.length) {
      container.replaceChildren(node('p', 'empty-note', 'No fields returned.'));
      return;
    }
    var list = node('dl', 'kv');
    keys.forEach(function (key) {
      var term = node('dt', '', labelForKey(key));
      var detail = node('dd');
      if (SENSITIVE_KEY.test(key)) {
        detail.append(node('span', 'redacted', '[redacted]'));
      } else {
        detail.append(cell(value[key]));
      }
      list.append(term, detail);
    });
    container.replaceChildren(list);
  }

  function renderStructured(container, value) {
    if (isRecord(value)) {
      renderKeyValues(container, value);
      return;
    }
    if (Array.isArray(value)) {
      renderRecords(container, value, []);
      return;
    }
    container.replaceChildren();
    container.append(cell(value));
  }

  function renderMetrics(container, metrics) {
    if (!isRecord(metrics)) {
      container.replaceChildren(unavailable());
      return;
    }
    var keys = Object.keys(metrics);
    if (!keys.length) {
      container.replaceChildren(node('p', 'empty-note', 'No metrics returned.'));
      return;
    }
    var grid = node('div', 'metric-grid');
    keys.forEach(function (key) {
      var card = node('div', 'metric');
      card.append(node('span', 'metric-label', labelForKey(key)));
      var valueBox = node('div', 'metric-value');
      if (SENSITIVE_KEY.test(key)) {
        valueBox.append(node('span', 'redacted', '[redacted]'));
      } else if (typeof metrics[key] === 'number' || typeof metrics[key] === 'boolean' || typeof metrics[key] === 'string') {
        valueBox.textContent = safeText(metrics[key]);
      } else {
        valueBox.append(cell(metrics[key]));
      }
      card.append(valueBox);
      grid.append(card);
    });
    container.replaceChildren(grid);
  }

  function makeTable(headers, label) {
    var wrap = node('div', 'table-wrap');
    var table = node('table');
    if (label) table.setAttribute('aria-label', label);
    var head = node('thead');
    var headRow = node('tr');
    headers.forEach(function (header) {
      var th = node('th', '', header[1]);
      th.scope = 'col';
      th.dataset.key = header[0];
      headRow.append(th);
    });
    head.append(headRow);
    table.append(head);
    var body = node('tbody');
    table.append(body);
    wrap.append(table);
    return { wrap: wrap, table: table, body: body };
  }

  function renderRecords(container, records, preferred) {
    if (!Array.isArray(records)) {
      container.replaceChildren(unavailable());
      return;
    }
    if (!records.length) {
      container.replaceChildren(node('p', 'empty-note', 'No records returned.'));
      return;
    }
    var allObjects = records.every(isRecord);
    if (!allObjects) {
      var simple = makeTable([['value', 'Value']], 'Returned records');
      records.forEach(function (record) {
        var row = node('tr');
        var data = node('td');
        data.append(cell(record));
        row.append(data);
        simple.body.append(row);
      });
      container.replaceChildren(simple.wrap);
      return;
    }

    var keys = [];
    (preferred || []).forEach(function (key) {
      if (records.some(function (record) { return Object.prototype.hasOwnProperty.call(record, key); }) && keys.indexOf(key) === -1) {
        keys.push(key);
      }
    });
    records.forEach(function (record) {
      Object.keys(record).forEach(function (key) {
        if (keys.indexOf(key) === -1) keys.push(key);
      });
    });

    if (!keys.length) {
      container.replaceChildren(node('p', 'empty-note', 'No fields returned.'));
      return;
    }

    var table = makeTable(keys.map(function (key) { return [key, labelForKey(key)]; }), 'Returned objects');
    records.forEach(function (record) {
      var row = node('tr');
      keys.forEach(function (key) {
        var data = node('td');
        if (SENSITIVE_KEY.test(key)) {
          data.append(node('span', 'redacted', '[redacted]'));
        } else if (Object.prototype.hasOwnProperty.call(record, key)) {
          data.append(cell(record[key]));
        } else {
          data.append(unavailableNode());
        }
        row.append(data);
      });
      table.body.append(row);
    });
    container.replaceChildren(table.wrap);
  }

  function renderRaw(container, title, value) {
    var json = jsonText(value);
    var signature = title + '\n' + json;
    if (container.dataset.rawSignature === signature) return;

    var wasOpen = false;
    var existing = container.querySelector('details.raw');
    if (existing) wasOpen = existing.open;
    container.dataset.rawSignature = signature;

    var details = node('details', 'raw');
    details.open = wasOpen;
    details.append(node('summary', '', 'Raw JSON — ' + title));

    var meta = node('div', 'raw-meta');
    meta.textContent = 'Fetched ' + (state.dataAt ? clockText(state.dataAt) : 'Unavailable') +
      ' · HTTP ' + (state.httpStatus === null || state.httpStatus === undefined ? 'Unavailable' : state.httpStatus) +
      ' · Run ' + safeText(state.data && state.data.run_id);
    details.append(meta);

    var pre = node('pre');
    pre.textContent = json;
    details.append(pre);
    container.replaceChildren(details);
  }

  function currentData() {
    return isRecord(state.data) ? Object.assign({}, state.data, state.inspected || {}) : {};
  }

  function isEmptyPayload() {
    if (!isRecord(state.data)) return false;
    var explicitEmpty = String(state.data.status || '').toUpperCase() === 'EMPTY' || state.data.available === false;
    if (!explicitEmpty) return false;
    var productionPresent = isRecord(state.data.production);
    var branchesPresent = Array.isArray(state.data.branches) && state.data.branches.length > 0;
    return !productionPresent && !branchesPresent;
  }

  function setViewState(target, text, kind) {
    if (!target) return;
    target.replaceChildren(badge(text, kind));
  }

  function renderChrome() {
    if (!dom.connection) return;
    var connectionText = 'Connecting';
    var connectionKind = 'neutral';
    if (state.error && state.data) {
      connectionText = 'Stale data';
      connectionKind = 'warning';
    } else if (state.error) {
      connectionText = 'Unavailable';
      connectionKind = 'failure';
    } else if (state.data) {
      if (isEmptyPayload()) {
        connectionText = 'No run yet';
        connectionKind = 'warning';
      } else {
        connectionText = 'Live';
        connectionKind = 'success';
      }
    }
    dom.connection.textContent = connectionText;
    dom.connection.className = 'pill ' + connectionKind;

    dom.topRun.textContent = (state.inspected ? 'Archived run: ' : 'Run: ') + safeText(currentData().run_id);
    dom.lastUpdated.textContent = state.dataAt ? 'Fetched ' + clockText(state.dataAt) : 'No successful fetch';
    dom.refresh.disabled = state.loading;
    dom.refresh.textContent = state.loading ? 'Refreshing…' : 'Refresh';
    dom.refresh.setAttribute('aria-busy', state.loading ? 'true' : 'false');
    if (dom.main) dom.main.setAttribute('aria-busy', state.loading ? 'true' : 'false');
  }

  function renderNotice() {
    if (!dom.notice) return;
    if (state.error) {
      var code = state.error.status ? 'HTTP ' + state.error.status : 'network error';
      var message;
      if (state.data) {
        message = 'Refresh failed (' + code + '): ' + state.error.message +
          '. Showing the last successful payload from ' + clockText(state.dataAt) + '.';
      } else {
        message = 'Demo data unavailable (' + code + '): ' + state.error.message +
          '. The console will retry every 3 seconds.';
      }
      dom.notice.hidden = false;
      dom.notice.className = 'notice ' + (state.data ? 'warning' : 'failure');
      dom.notice.textContent = message;
      return;
    }
    if (!state.data) {
      dom.notice.hidden = false;
      dom.notice.className = 'notice neutral';
      dom.notice.textContent = 'Connecting to /api/demo…';
      return;
    }
    if (isEmptyPayload()) {
      dom.notice.hidden = false;
      dom.notice.className = 'notice warning';
      dom.notice.textContent = 'No completed demo run is available yet. The console will refresh every 3 seconds.';
      return;
    }
    dom.notice.hidden = true;
    dom.notice.className = 'notice';
    dom.notice.textContent = '';
  }

  function renderOverview() {
    var data = currentData();
    var production = isRecord(data.production) ? data.production : null;
    var advice = isRecord(data.advice) ? data.advice : null;

    renderFacts(dom.identityList, [
      ['Run ID', data.run_id],
      ['Status', has(data.status) ? badge(String(data.status), statusKind(data.status)) : badge('Unavailable', 'warning')],
      ['Mode', data.mode],
      ['Scenario', data.scenario],
      ['Updated at', formatTimestamp(data.updated_at)],
      ['Source', node('span', 'mono', '/api/demo · GET · 3 s')],
      ['Last successful fetch', state.dataAt ? clockText(state.dataAt) : undefined],
      ['HTTP status', state.httpStatus === null || state.httpStatus === undefined ? undefined : String(state.httpStatus)]
    ]);

    if (!advice) {
      dom.overviewAdvice.replaceChildren(unavailable());
    } else {
      renderFacts(dom.overviewAdvice, [
        ['Decision', has(advice.decision) ? badge(String(advice.decision), statusKind(advice.decision)) : null],
        ['Best action', advice.best_action],
        ['Method', advice.method],
        ['Reason', advice.reason]
      ]);
    }

    if (!production) {
      dom.overviewProduction.replaceChildren(unavailable());
    } else {
      renderFacts(dom.overviewProduction, [
        ['Branch ID', production.branch_id],
        ['Action', production.action],
        ['Anchor ID', production.anchor_id],
        ['Watermark', production.watermark],
        ['Audit', summaryText(production.audit)],
        ['Unchanged', summaryText(production.unchanged)]
      ]);
    }

    renderGuidedSteps(data);
    renderHistory(data.history, data.run_id);
    renderRaw(dom.overviewRaw, 'full /api/demo payload',
      state.data || (state.error ? { error: state.error.message, http_status: state.httpStatus } : null));

    setViewState(dom.overviewState,
      has(data.status) ? String(data.status) : 'Unavailable',
      has(data.status) ? statusKind(data.status) : 'warning');
  }

  function renderGuidedSteps(data) {
    if (!dom.guidedSteps) return;
    var production = isRecord(data.production) ? data.production : null;
    var advice = isRecord(data.advice) ? data.advice : null;
    var branches = Array.isArray(data.branches) ? data.branches : null;
    var infra = isRecord(data.infrastructure) ? data.infrastructure : null;
    var research = isRecord(data.research) ? data.research : null;
    var evidencePresent = (production && has(production.audit)) || has(data.events) ||
      (branches && branches.some(function (branch) { return isRecord(branch) && has(branch.evidence); }));
    var infraPresent = infra && ['containers', 'jobs', 'pods', 'events'].some(function (key) {
      return Array.isArray(infra[key]);
    });
    var researchPresent = research && (has(research.independent) || has(research.development));

    var states = {
      identity: has(data.run_id)
        ? { text: 'Run ID present', kind: 'success' }
        : { text: 'Unavailable', kind: 'warning' },
      production: production && has(production.branch_id)
        ? { text: 'Actual observation present', kind: 'success' }
        : { text: 'Unavailable', kind: 'warning' },
      comparison: branches && branches.length
        ? { text: branches.length + (branches.length === 1 ? ' branch record' : ' branch records'), kind: 'success' }
        : { text: 'Unavailable', kind: 'warning' },
      advice: advice && has(advice.decision)
        ? { text: 'Decision: ' + advice.decision, kind: statusKind(advice.decision) }
        : { text: 'Unavailable', kind: 'warning' },
      reliability: evidencePresent
        ? { text: 'Evidence fields present', kind: 'success' }
        : { text: 'Unavailable', kind: 'warning' },
      infrastructure: infraPresent
        ? { text: 'Reported', kind: 'success' }
        : { text: 'Unavailable', kind: 'warning' },
      research: researchPresent
        ? { text: 'Offline SUMO data', kind: 'warning' }
        : { text: 'Unavailable', kind: 'warning' }
    };

    dom.guidedSteps.replaceChildren();
    GUIDED_STEPS.forEach(function (step) {
      var item = node('li', 'guided-step');
      item.dataset.step = step.id;
      item.append(node('span', 'step-index', step.number));
      var button = node('button', 'step-button', step.label);
      button.type = 'button';
      button.dataset.go = step.view;
      item.append(button);
      var status = node('span', 'step-state');
      status.append(badge(states[step.id].text, states[step.id].kind));
      item.append(status);
      dom.guidedSteps.append(item);
    });
  }

  function renderHistory(history, currentRunId) {
    if (!Array.isArray(history)) {
      dom.history.replaceChildren(unavailable());
      return;
    }
    if (!history.length) {
      dom.history.replaceChildren(node('p', 'empty-note', 'No history entries returned.'));
      return;
    }
    var list = node('ul', 'history-list');
    var entries = history.slice().reverse();
    if (state.inspected) entries.unshift(state.data);
    entries.forEach(function (entry) {
      var item = node('li', 'history-item');
      if (!isRecord(entry)) {
        item.append(cell(entry));
        list.append(item);
        return;
      }
      var head = node('div', 'history-head');
      head.append(node('span', 'history-run mono', has(entry.run_id) ? String(entry.run_id) : 'Unavailable'));
      head.append(statusBadge(entry.status));
      if (has(entry.run_id) && has(currentRunId) && entry.run_id === currentRunId) {
        head.append(badge('Current', 'accent'));
      }
      var isLive = entry === state.data;
      var inspect = node('button', 'button', isLive ? 'Return to live' : 'Inspect run');
      inspect.type = 'button';
      inspect.addEventListener('click', function () {
        state.inspected = isLive ? null : entry;
        state.renderedSignature = null;
        renderAll();
        selectView(isLive ? 'overview' : 'decisions', true);
      });
      head.append(inspect);
      item.append(head);

      var meta = node('p', 'history-meta');
      meta.textContent = 'Mode: ' + safeText(entry.mode) +
        ' · Scenario: ' + safeText(entry.scenario) +
        ' · Updated: ' + formatTimestamp(entry.updated_at);
      item.append(meta);

      var rest = {};
      Object.keys(entry).forEach(function (key) {
        if (key !== 'run_id' && key !== 'status' && key !== 'mode' && key !== 'scenario' && key !== 'updated_at') {
          rest[key] = entry[key];
        }
      });
      if (Object.keys(rest).length) {
        var details = node('div', 'history-kv');
        renderKeyValues(details, rest);
        item.append(details);
      }
      list.append(item);
    });
    dom.history.replaceChildren(list);
  }

  function renderDecisions() {
    var data = currentData();
    var production = isRecord(data.production) ? data.production : null;

    if (!production) {
      dom.productionFacts.replaceChildren(unavailable());
      dom.productionBefore.replaceChildren(unavailable());
      dom.productionAfter.replaceChildren(unavailable());
      dom.productionUnchanged.replaceChildren(unavailable());
      dom.productionMetrics.replaceChildren(unavailable());
    } else {
      renderFacts(dom.productionFacts, [
        ['Branch ID', production.branch_id],
        ['Action', production.action],
        ['Anchor ID', production.anchor_id],
        ['Watermark', production.watermark],
        ['Audit', summaryText(production.audit)],
        ['Unchanged', summaryText(production.unchanged)]
      ]);
      renderStructured(dom.productionBefore, production.before);
      renderStructured(dom.productionAfter, production.after);
      renderStructured(dom.productionUnchanged, production.unchanged);
      renderMetrics(dom.productionMetrics, production.metrics);
    }

    if (!isRecord(data.advice)) {
      dom.adviceDetail.replaceChildren(unavailable());
    } else {
      var advice = data.advice;
      var known = ['decision', 'reason', 'best_action', 'method'];
      var rows = [
        ['Decision', has(advice.decision) ? badge(String(advice.decision), statusKind(advice.decision)) : null],
        ['Best action', advice.best_action],
        ['Method', advice.method],
        ['Reason', advice.reason]
      ];
      Object.keys(advice).forEach(function (key) {
        if (known.indexOf(key) === -1) {
          rows.push([labelForKey(key), SENSITIVE_KEY.test(key) ? '[redacted]' : advice[key]]);
        }
      });
      renderFacts(dom.adviceDetail, rows);
    }

    if (!Array.isArray(data.branches)) {
      dom.branchLedger.replaceChildren(unavailable());
    } else if (!data.branches.length) {
      dom.branchLedger.replaceChildren(node('p', 'empty-note', 'No branch records returned.'));
    } else {
      var ledger = makeTable([
        ['branch_id', 'Branch ID'],
        ['role', 'Role'],
        ['action', 'Action'],
        ['status', 'Status'],
        ['job', 'Job'],
        ['pod', 'Pod'],
        ['namespace', 'Namespace']
      ], 'Branch ledger');
      data.branches.forEach(function (branch) {
        var row = node('tr');
        if (!isRecord(branch)) {
          var single = node('td');
          single.append(cell(branch));
          row.append(single);
          ledger.body.append(row);
          return;
        }
        if (roleKind(branch.role) === 'production') row.className = 'is-production';
        var values = [
          cell(branch.branch_id),
          roleBadge(branch.role),
          cell(branch.action),
          statusBadge(branch.status),
          cell(branch.job),
          cell(branch.pod),
          cell(branch.namespace)
        ];
        values.forEach(function (value) {
          var dataCell = node('td');
          dataCell.append(value);
          row.append(dataCell);
        });
        ledger.body.append(row);
      });
      dom.branchLedger.replaceChildren(ledger.wrap);
    }

    renderRaw(dom.decisionsRaw, 'production', data.production);
    setViewState(dom.decisionsState,
      production && has(production.branch_id) ? 'Actual present' : 'Unavailable',
      production && has(production.branch_id) ? 'success' : 'warning');
  }

  function advantageBar(value, maxAbs) {
    if (value === null) return unavailableNode();
    var wrap = node('span', 'bar-cell');
    var track = node('span', 'bar-track');
    track.setAttribute('aria-hidden', 'true');
    track.append(node('span', 'bar-zero'));
    if (value !== 0 && maxAbs > 0) {
      var width = Math.min(50, (Math.abs(value) / maxAbs) * 50);
      var fill = node('span', 'bar-fill ' + (value < 0 ? 'negative' : 'positive'));
      fill.style.left = (value < 0 ? 50 - width : 50) + '%';
      fill.style.width = width + '%';
      track.append(fill);
    }
    wrap.append(track);
    return wrap;
  }

  function renderComparison() {
    var data = currentData();
    var branches = Array.isArray(data.branches) ? data.branches : null;

    if (!branches) {
      dom.comparisonNote.textContent = 'No branch array was returned, so no comparison chart was drawn.';
      dom.comparisonTable.replaceChildren(unavailable());
      dom.comparisonEvidence.replaceChildren(unavailable());
      renderRaw(dom.comparisonRaw, 'branches', data.branches);
      setViewState(dom.comparisonState, 'Unavailable', 'warning');
      return;
    }
    if (!branches.length) {
      dom.comparisonNote.textContent = 'No branch records were returned, so no comparison chart was drawn.';
      dom.comparisonTable.replaceChildren(node('p', 'empty-note', 'No branch records returned.'));
      dom.comparisonEvidence.replaceChildren(node('p', 'empty-note', 'No branch records returned.'));
      renderRaw(dom.comparisonRaw, 'branches', branches);
      setViewState(dom.comparisonState, 'No branches', 'warning');
      return;
    }

    var advantages = branches.map(function (branch) {
      return isRecord(branch) && typeof branch.advantage === 'number' && Number.isFinite(branch.advantage)
        ? branch.advantage
        : null;
    });
    var numericAdvantages = advantages.filter(function (value) { return value !== null; });
    var maxAbs = numericAdvantages.reduce(function (maximum, value) {
      return Math.max(maximum, Math.abs(value));
    }, 0);

    if (numericAdvantages.length) {
      dom.comparisonNote.textContent = 'Bars share one scale across returned numeric advantage values. Negative values sit left of zero; production rows remain actual observations.';
    } else {
      dom.comparisonNote.textContent = 'No numeric advantage values were returned, so no comparison chart was drawn.';
    }

    var table = makeTable([
      ['branch_id', 'Branch ID'],
      ['role', 'Role'],
      ['action', 'Action'],
      ['status', 'Status'],
      ['utility', 'Utility'],
      ['advantage', 'Advantage'],
      ['scale', 'Scaled advantage']
    ], 'Branch outcome comparison');

    branches.forEach(function (branch, index) {
      var row = node('tr');
      if (isRecord(branch)) {
        if (roleKind(branch.role) === 'production') row.className = 'is-production';
        var values = [
          cell(branch.branch_id),
          roleBadge(branch.role),
          cell(branch.action),
          statusBadge(branch.status),
          cell(branch.utility),
          cell(branch.advantage),
          advantageBar(advantages[index], maxAbs)
        ];
        values.forEach(function (value) {
          var dataCell = node('td');
          dataCell.append(value);
          row.append(dataCell);
        });
      } else {
        var only = node('td');
        only.append(cell(branch));
        row.append(only);
      }
      table.body.append(row);
    });
    dom.comparisonTable.replaceChildren(table.wrap);
    renderComparisonEvidence(branches);
    renderRaw(dom.comparisonRaw, 'branches', branches);
    setViewState(dom.comparisonState,
      branches.length + (branches.length === 1 ? ' branch' : ' branches'),
      'success');
  }

  function renderComparisonEvidence(branches) {
    var list = node('ul', 'branch-list');
    branches.forEach(function (branch) {
      var item = node('li', 'branch-item');
      if (!isRecord(branch)) {
        item.append(cell(branch));
        list.append(item);
        return;
      }
      var details = node('details', 'branch-detail');
      var summary = node('summary', 'branch-summary');
      summary.append(roleBadge(branch.role));
      summary.append(node('span', 'branch-name', has(branch.branch_id) ? String(branch.branch_id) : 'Unavailable'));
      summary.append(node('span', 'branch-action mono', has(branch.action) ? String(branch.action) : 'Unavailable'));
      summary.append(statusBadge(branch.status));
      details.append(summary);

      var body = node('div', 'branch-body');
      renderFacts(body, [
        ['Job', branch.job],
        ['Pod', branch.pod],
        ['Namespace', branch.namespace],
        ['Timestamps', branch.timestamps],
        ['Evidence', branch.evidence],
        ['Utility', branch.utility],
        ['Advantage', branch.advantage],
        ['Error', branch.error]
      ]);
      details.append(body);
      item.append(details);
      list.append(item);
    });
    dom.comparisonEvidence.replaceChildren(list);
  }

  function renderReliability() {
    var data = currentData();
    var production = isRecord(data.production) ? data.production : null;
    var branches = Array.isArray(data.branches) ? data.branches : null;

    if (!branches) {
      dom.evidenceLedger.replaceChildren(unavailable());
    } else if (!branches.length) {
      dom.evidenceLedger.replaceChildren(node('p', 'empty-note', 'No branch records returned.'));
    } else if (!branches.every(isRecord)) {
      renderRecords(dom.evidenceLedger, branches, []);
    } else {
      var ledger = makeTable([
        ['branch_id', 'Branch'],
        ['role', 'Role'],
        ['status', 'Status'],
        ['evidence', 'Evidence'],
        ['error', 'Error']
      ], 'Branch evidence ledger');
      branches.forEach(function (branch) {
        var row = node('tr');
        var values = [
          cell(branch.branch_id),
          roleBadge(branch.role),
          statusBadge(branch.status),
          cell(branch.evidence),
          cell(branch.error)
        ];
        values.forEach(function (value) {
          var dataCell = node('td');
          dataCell.append(value);
          row.append(dataCell);
        });
        ledger.body.append(row);
      });
      dom.evidenceLedger.replaceChildren(ledger.wrap);
    }

    if (!production || !has(production.audit)) {
      dom.productionAudit.replaceChildren(unavailable());
    } else if (Array.isArray(production.audit)) {
      renderRecords(dom.productionAudit, production.audit, PREFERRED_KEYS.audit);
    } else if (isRecord(production.audit)) {
      renderKeyValues(dom.productionAudit, production.audit);
    } else {
      dom.productionAudit.replaceChildren();
      dom.productionAudit.append(cell(production.audit));
    }

    renderStructured(dom.unchangedCheck, production ? production.unchanged : undefined);
    renderErrors(dom.reliabilityErrors, branches);
    renderRecords(dom.reliabilityEvents, data.events, PREFERRED_KEYS.events);

    var slice = {};
    if (production && has(production.audit)) slice.audit = production.audit;
    if (production && has(production.unchanged)) slice.unchanged = production.unchanged;
    if (branches) {
      slice.branches = branches.map(function (branch) {
        if (!isRecord(branch)) return branch;
        return {
          branch_id: branch.branch_id,
          role: branch.role,
          status: branch.status,
          evidence: branch.evidence,
          error: branch.error
        };
      });
    }
    if (has(data.events)) slice.events = data.events;
    renderRaw(dom.reliabilityRaw, 'reliability evidence', Object.keys(slice).length ? slice : null);

    var evidencePresent = (production && has(production.audit)) || has(data.events) ||
      (branches && branches.some(function (branch) { return isRecord(branch) && has(branch.evidence); }));
    setViewState(dom.reliabilityState,
      evidencePresent ? 'Evidence fields present' : 'Unavailable',
      evidencePresent ? 'success' : 'warning');
  }

  function renderErrors(container, branches) {
    if (!Array.isArray(branches)) {
      container.replaceChildren(unavailable());
      return;
    }
    if (!branches.length) {
      container.replaceChildren(node('p', 'empty-note', 'No branch records returned.'));
      return;
    }
    var records = branches.filter(isRecord);
    var fieldPresent = records.some(function (branch) {
      return Object.prototype.hasOwnProperty.call(branch, 'error');
    });
    if (!fieldPresent) {
      container.replaceChildren(unavailable('Unavailable (no error field returned)'));
      return;
    }
    var reported = records.filter(function (branch) { return has(branch.error); });
    if (!reported.length) {
      container.replaceChildren(node('p', 'empty-note', 'No branch error values reported.'));
      return;
    }
    var list = node('ul', 'error-list');
    reported.forEach(function (branch) {
      var item = node('li', 'error-item');
      var head = node('div', 'error-head');
      head.append(roleBadge(branch.role));
      head.append(node('span', 'mono', has(branch.branch_id) ? String(branch.branch_id) : 'Unavailable'));
      head.append(statusBadge(branch.status));
      item.append(head);
      var value = node('div', 'error-value');
      value.append(cell(branch.error));
      item.append(value);
      list.append(item);
    });
    container.replaceChildren(list);
  }

  function renderInfrastructure() {
    var data = currentData();
    var infra = isRecord(data.infrastructure) ? data.infrastructure : null;

    renderFacts(dom.infraScope, [
      ['Service', infra ? infra.service : undefined],
      ['Namespace', infra ? infra.namespace : undefined]
    ]);

    renderRecords(dom.infraContainers, infra ? infra.containers : undefined, PREFERRED_KEYS.containers);
    renderRecords(dom.infraJobs, infra ? infra.jobs : undefined, PREFERRED_KEYS.jobs);
    renderRecords(dom.infraPods, infra ? infra.pods : undefined, PREFERRED_KEYS.pods);
    renderRecords(dom.infraEvents, infra ? infra.events : undefined, PREFERRED_KEYS.events);
    renderRaw(dom.infrastructureRaw, 'infrastructure', data.infrastructure);

    var lists = 0;
    var total = 0;
    if (infra) {
      ['containers', 'jobs', 'pods', 'events'].forEach(function (key) {
        if (Array.isArray(infra[key])) {
          lists += 1;
          total += infra[key].length;
        }
      });
    }
    if (!infra) {
      setViewState(dom.infrastructureState, 'Unavailable', 'warning');
    } else if (lists) {
      setViewState(dom.infrastructureState,
        total + (total === 1 ? ' record' : ' records'),
        total ? 'success' : 'warning');
    } else if (has(infra.service) || has(infra.namespace)) {
      setViewState(dom.infrastructureState, 'Scope only', 'warning');
    } else {
      setViewState(dom.infrastructureState, 'Unavailable', 'warning');
    }
  }

  function renderResearchObject(container, value) {
    if (isRecord(value)) {
      renderKeyValues(container, value);
      return;
    }
    if (Array.isArray(value)) {
      renderRecords(container, value, []);
      return;
    }
    container.replaceChildren();
    container.append(cell(value));
  }

  function renderResearch() {
    var data = currentData();
    var research = isRecord(data.research) ? data.research : null;
    var independent = research && research.independent;
    var development = research && research.development;
    var independentReport = independent && isRecord(independent.report) ? independent.report : null;
    var regimeResults = independentReport && isRecord(independentReport.regime_results)
      ? independentReport.regime_results
      : null;
    if (regimeResults) {
      var predictors = [];
      Object.keys(regimeResults).forEach(function (regime) {
        var cohort = regimeResults[regime];
        if (!isRecord(cohort) || !isRecord(cohort.predictors) || !isRecord(cohort.gates)) return;
        var fixed = isRecord(cohort.gates.fixed_30) ? cohort.gates.fixed_30 : null;
        ['original_residual', 'corrected'].forEach(function (name) {
          var row = cohort.predictors[name];
          if (!isRecord(row)) return;
          predictors.push({demand: regime === 'test' ? 'Ordinary' : 'Shift', predictor: name,
            differential_mae_vehicles: row.differential_mae, pairwise_accuracy_pct: 100 * row.pairwise_accuracy,
            top_action_regret_vehicles: row.regret, beneficial_recall_pct: 100 * row.beneficial_recall,
            harmful_recall_pct: 100 * row.harmful_recall,
            fixed_gate_advice: name === 'corrected' ? fixed && fixed.advised : null,
            fixed_gate_harmful: name === 'corrected' ? fixed && fixed.harmful : null});
        });
      });
      if (predictors.length) renderRecords(dom.researchIndependent, predictors, Object.keys(predictors[0]));
      else renderResearchObject(dom.researchIndependent, independent);
    } else renderResearchObject(dom.researchIndependent, independent);

    var developmentReport = development && isRecord(development.report) ? development.report : null;
    var comparison = developmentReport && isRecord(developmentReport.comparison)
      ? developmentReport.comparison
      : null;
    if (comparison) {
      var comparisons = [];
      Object.keys(comparison).forEach(function (name) {
        var row = comparison[name];
        if (!isRecord(row)) return;
        comparisons.push({gate: name, advised: row.advised, eligible: row.eligible, harmful: row.harm_count,
          coverage_pct: 100 * row.coverage, gain_per_eligible_vehicles: row.utility_per_eligible});
      });
      if (comparisons.length) renderRecords(dom.researchDevelopment, comparisons, Object.keys(comparisons[0]));
      else renderResearchObject(dom.researchDevelopment, development);
    } else renderResearchObject(dom.researchDevelopment, development);
    var curve = developmentReport && Array.isArray(developmentReport.fixed_margin_curve)
      ? developmentReport.fixed_margin_curve.map(function (row) {
        return {margin_vehicles: row.margin, coverage_pct: 100 * row.coverage,
          harmful_advice_pct: row.harm_per_advised == null ? null : 100 * row.harm_per_advised,
          harmful_episode_pct: 100 * row.any_harm_per_episode,
          gain_per_eligible_vehicles: row.utility_per_eligible};
      }) : [];
    if (curve.length) {
      var curvePanel = node('div');
      renderRecords(curvePanel, curve, Object.keys(curve[0]));
      dom.researchDevelopment.append(node('h3', null, 'Risk and utility by fixed margin'), curvePanel);
    }
    renderRaw(dom.researchRaw, 'research', data.research);

    var present = research && (has(research.independent) || has(research.development));
    setViewState(dom.researchState, present ? 'Offline SUMO' : 'Unavailable', 'warning');
  }

  function payloadSignature() {
    if (state.data) {
      try {
        return 'data:' + JSON.stringify(state.data);
      } catch (error) {
        return 'data:unserializable';
      }
    }
    if (state.error) {
      return 'error:' + (state.error.status || '') + ':' + state.error.message;
    }
    return 'empty';
  }

  function renderAll() {
    renderChrome();
    renderNotice();
    var signature = payloadSignature();
    if (signature === state.renderedSignature) return;
    state.renderedSignature = signature;
    renderOverview();
    renderDecisions();
    renderComparison();
    renderReliability();
    renderInfrastructure();
    renderResearch();
  }

  async function fetchDemo() {
    if (state.loading) return;
    state.loading = true;
    state.lastAttemptAt = new Date();
    renderChrome();

    var status = null;
    var controller = typeof AbortController === 'function' ? new AbortController() : null;
    var timer = controller ? window.setTimeout(function () { controller.abort(); }, FETCH_TIMEOUT_MS) : null;

    try {
      var response = await fetch(API_PATH, {
        method: 'GET',
        cache: 'no-store',
        credentials: 'omit',
        headers: { Accept: 'application/json' },
        signal: controller ? controller.signal : undefined
      });
      status = response.status;

      var payload = null;
      var parseFailed = false;
      try {
        payload = await response.json();
      } catch (error) {
        parseFailed = true;
      }

      if (!response.ok) {
        var detail = isRecord(payload) && typeof payload.error === 'string' ? payload.error : null;
        var httpError = new Error(detail || 'HTTP ' + response.status);
        httpError.status = response.status;
        throw httpError;
      }
      if (parseFailed) throw new Error('Response was not valid JSON.');
      if (!isRecord(payload)) throw new Error('Response did not contain a JSON object.');

      state.data = payload;
      state.dataAt = new Date();
      state.error = null;
      state.httpStatus = response.status;
    } catch (error) {
      state.error = {
        message: error && error.name === 'AbortError'
          ? 'Request timed out.'
          : (error && error.message ? error.message : 'Request failed.'),
        status: status
      };
      // Keep the status paired with the payload that is still displayed; the failed attempt's code lives in state.error.
    } finally {
      if (timer !== null) window.clearTimeout(timer);
      state.loading = false;
      renderAll();
    }
  }

  function selectView(name, focusHeading) {
    var panel = document.querySelector('[data-view-panel="' + name + '"]');
    if (!panel) return;
    state.view = name;

    document.querySelectorAll('[data-view-panel]').forEach(function (item) {
      item.hidden = item !== panel;
    });
    document.querySelectorAll('.nav-item[data-view]').forEach(function (button) {
      var active = button.dataset.view === name;
      button.classList.toggle('is-active', active);
      if (active) button.setAttribute('aria-current', 'page');
      else button.removeAttribute('aria-current');
    });

    if (focusHeading) {
      var heading = panel.querySelector('h1');
      if (heading) {
        try {
          heading.focus({ preventScroll: true });
        } catch (error) {
          heading.focus();
        }
      }
    }
  }

  function bindEvents() {
    dom.refresh.addEventListener('click', fetchDemo);
    document.querySelectorAll('.nav-item[data-view]').forEach(function (button) {
      button.addEventListener('click', function () {
        selectView(button.dataset.view, true);
      });
    });
    dom.guidedSteps.addEventListener('click', function (event) {
      var target = event.target;
      var button = target && typeof target.closest === 'function' ? target.closest('[data-go]') : null;
      if (button) selectView(button.dataset.go, true);
    });
  }

  function init() {
    dom = {
      main: document.getElementById('main'),
      connection: document.getElementById('connection-pill'),
      topRun: document.getElementById('top-run'),
      lastUpdated: document.getElementById('last-updated'),
      refresh: document.getElementById('refresh-button'),
      notice: document.getElementById('notice'),
      overviewState: document.getElementById('overview-state'),
      identityList: document.getElementById('identity-list'),
      overviewAdvice: document.getElementById('overview-advice'),
      overviewProduction: document.getElementById('overview-production'),
      guidedSteps: document.getElementById('guided-steps'),
      history: document.getElementById('history'),
      overviewRaw: document.getElementById('overview-raw'),
      decisionsState: document.getElementById('decisions-state'),
      productionFacts: document.getElementById('production-facts'),
      productionBefore: document.getElementById('production-before'),
      productionAfter: document.getElementById('production-after'),
      productionUnchanged: document.getElementById('production-unchanged'),
      productionMetrics: document.getElementById('production-metrics'),
      adviceDetail: document.getElementById('advice-detail'),
      branchLedger: document.getElementById('branch-ledger'),
      decisionsRaw: document.getElementById('decisions-raw'),
      comparisonState: document.getElementById('comparison-state'),
      comparisonNote: document.getElementById('comparison-note'),
      comparisonTable: document.getElementById('comparison-table'),
      comparisonEvidence: document.getElementById('comparison-evidence'),
      comparisonRaw: document.getElementById('comparison-raw'),
      reliabilityState: document.getElementById('reliability-state'),
      evidenceLedger: document.getElementById('evidence-ledger'),
      productionAudit: document.getElementById('production-audit'),
      unchangedCheck: document.getElementById('unchanged-check'),
      reliabilityErrors: document.getElementById('reliability-errors'),
      reliabilityEvents: document.getElementById('reliability-events'),
      reliabilityRaw: document.getElementById('reliability-raw'),
      infrastructureState: document.getElementById('infrastructure-state'),
      infraScope: document.getElementById('infra-scope'),
      infraContainers: document.getElementById('infra-containers'),
      infraJobs: document.getElementById('infra-jobs'),
      infraPods: document.getElementById('infra-pods'),
      infraEvents: document.getElementById('infra-events'),
      infrastructureRaw: document.getElementById('infrastructure-raw'),
      researchState: document.getElementById('research-state'),
      researchIndependent: document.getElementById('research-independent'),
      researchDevelopment: document.getElementById('research-development'),
      researchRaw: document.getElementById('research-raw')
    };

    bindEvents();
    selectView('overview', false);
    renderAll();
    fetchDemo();
    window.setInterval(fetchDemo, REFRESH_MS);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
