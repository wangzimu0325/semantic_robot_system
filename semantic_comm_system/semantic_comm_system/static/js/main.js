/**
 * 人机协作任务导向的实时网络智能体系统 - 前端主逻辑 V5
 * 纯 AI2-THOR 3D 模式，移除 2D/VAE/PEERNet 相关代码
 */

let sceneState = null;
let isRunning = false;
let simulatorMode = 'ai2thor';
let sceneFramePoller = null;
let currentTargetItem = null;
let currentTargetLocation = null;
let latencyChart = null;
let throughputChart = null;

const OBJECT_NAME_MAP = {
    apple: '苹果', tomato: '番茄', lettuce: '生菜', banana: '香蕉', orange: '橙子', egg: '鸡蛋',
    mug: '马克杯', cup: '水杯', bowl: '碗', plate: '盘子', spoon: '勺子', ladle: '汤勺',
    fork: '叉子', knife: '刀', butterknife: '黄油刀', pan: '平底锅', pot: '汤锅', kettle: '水壶',
    bottle: '瓶子', winebottle: '酒瓶', saltshaker: '盐瓶', peppershaker: '胡椒瓶',
    sponge: '海绵', dishsponge: '海绵', cloth: '抹布', tissuebox: '纸巾盒',
    laptop: '笔记本电脑', remotecontrol: '遥控器', newspaper: '报纸', watch: '手表',
    keychain: '钥匙串', box: '盒子', statue: '摆件', creditcard: '卡片', wateringcan: '浇水壶',
    book: '书', vase: '花瓶', pillow: '枕头', boots: '靴子', cabinet: '橱柜', countertop: '台面'
};

function humanizeObjectName(raw) {
    const text = String(raw || '').trim();
    if (!text) return '未知物体';
    const lower = text.toLowerCase();
    for (const [key, value] of Object.entries(OBJECT_NAME_MAP)) {
        if (lower.includes(key)) return value;
    }
    return text.replace(/_[a-f0-9]+$/i, '').replace(/([a-z])([A-Z])/g, '$1 $2');
}

// ==================== 初始化 ====================
document.addEventListener('DOMContentLoaded', async () => {
    loadPresetDescription();
    renderPreferenceExamples();
    [1, 2, 3, 4].forEach(i => {
        const el = document.getElementById(`prefInput${i}`);
        if (el) el.addEventListener('input', renderPreferenceExamples);
    });
    await refreshLLMModels();
});

function loadPresetDescription() {
    const desc = document.getElementById('presetDesc');
    if (desc) desc.textContent = '请在下方输入 3–4 条偏好示例，大模型将现场归纳规则并完成决策。';
}

function onPresetChange() { loadPresetDescription(); }
function getSelectedPreset() { return 'custom'; }
function getUserPreferences() {
    return [1, 2, 3, 4]
        .map(i => document.getElementById(`prefInput${i}`)?.value?.trim() || '')
        .filter(Boolean);
}
function getSelectedLLMModel() {
    const sel = document.getElementById('llmModelSelect');
    return sel ? sel.value : '';
}

function formatDiagnostics(diag) {
    if (!diag) return '';
    const lines = [];
    if (diag.source) lines.push(`来源：${diag.source}`);
    if (diag.model) lines.push(`模型：${diag.model}`);
    if (diag.parsed_ok !== undefined) lines.push(`解析成功：${diag.parsed_ok ? '是' : '否'}`);
    if (diag.fallback_used !== undefined) lines.push(`是否回退：${diag.fallback_used ? '是' : '否'}`);
    if (diag.invalid_location_count !== undefined) lines.push(`非法位置数：${diag.invalid_location_count}`);
    if (Array.isArray(diag.available_locations) && diag.available_locations.length) {
        lines.push(`候选位置：${diag.available_locations.slice(0, 8).join('，')}`);
    }
    if (diag.last_error) lines.push(`错误：${diag.last_error}`);
    const meta = lines.length > 0
        ? `<div class="text-muted" style="font-size:11px;line-height:1.6">${lines.join(' ｜ ')}</div>`
        : '';
    const raw = diag.raw_llm_output
        ? `<details style="margin-top:6px"><summary style="cursor:pointer;font-size:11px;color:#94a3b8">查看原始 LLM 输出</summary><pre style="font-size:10px;background:#0f172a;color:#94a3b8;padding:8px;border-radius:6px;overflow:auto;max-height:180px;margin-top:4px;white-space:pre-wrap">${String(diag.raw_llm_output).replace(/</g, '&lt;').replace(/>/g, '&gt;')}</pre></details>`
        : '';
    return meta + raw;
}


async function refreshLLMModels() {
    const sel = document.getElementById('llmModelSelect');
    const hint = document.getElementById('llmModelHint');
    const healthHint = document.getElementById('llmHealthHint');
    const badge = document.getElementById('llmProviderBadge');
    if (!sel || !hint) return;

    hint.textContent = '正在加载模型...';
    if (healthHint) healthHint.textContent = '';
    sel.innerHTML = '';
    try {
        const [modelsResp, statusResp] = await Promise.all([
            fetch('/api/llm/models'),
            fetch('/api/llm/status')
        ]);
        const modelsData = await modelsResp.json();
        const statusData = await statusResp.json();

        const models = modelsData.models || [];
        const current = modelsData.current_model || statusData.model || 'glm-4-flash';
        if (models.length === 0) {
            hint.textContent = '暂无可用模型';
            if (badge) {
                const keyMask = statusData.key_masked ? ` ｜ Key: ${statusData.key_masked}` : '';
                badge.textContent = `${(statusData.provider || 'zhipu').toUpperCase()}${keyMask}`;
            }
            return;
        }
        models.forEach(m => {
            const opt = document.createElement('option');
            opt.value = m;
            opt.textContent = m;
            if (m === current) opt.selected = true;
            sel.appendChild(opt);
        });
        hint.textContent = `可选云端模型: ${models.length} 个`;
        if (badge) {
            const keyMask = statusData.key_masked ? ` ｜ Key: ${statusData.key_masked}` : '';
            badge.textContent = `${(statusData.provider || 'zhipu').toUpperCase()} · ${statusData.model || current || ''}${keyMask}`;
        }
    } catch (e) {
        hint.textContent = '加载失败，请检查后端连接';
        console.error('加载模型失败:', e);
    }
}

async function checkSelectedLLMModel() {
    const sel = document.getElementById('llmModelSelect');
    const healthHint = document.getElementById('llmHealthHint');
    if (!sel || !healthHint) return;
    const model = sel.value;
    healthHint.textContent = `检测中 ${model}...`;
    try {
        const resp = await fetch('/api/llm/check_model', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ model_id: model })
        });
        const data = await resp.json();
        if (data.healthy) {
            healthHint.innerHTML = `<span class="text-success">✅ 可用</span>`;
        } else {
            healthHint.innerHTML = `<span class="text-danger">❌ 不可用 (${data.status_code}): ${data.message || ''}</span>`;
        }
    } catch (e) {
        healthHint.innerHTML = `<span class="text-danger">❌ 检测失败</span>`;
    }
}

// ==================== 场景初始化 ====================
async function initScene() {
    updateStatus('正在初始化场景...', 'warning');
    resetSemanticAndPEERNet();
    const sceneType = document.getElementById('sceneSelect')?.value || 'random';
    try {
        const resp = await fetch('/api/scene/init', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ num_objects: 10, scene_type: sceneType })
        });
        const data = await resp.json();
        if (data.success) {
            sceneState = data.scene;
            simulatorMode = data.simulator?.backend || 'ai2thor';

            const frameBase64 = data.simulator?.frame_base64;
            if (frameBase64) {
                showFrame(frameBase64);
                updateStatus('AI2-THOR 3D 场景已加载', 'success');
            } else {
                const fallbackImage = data.scene?.scene_image;
                if (fallbackImage) {
                    showSceneImage(`/static/images/scenes/${fallbackImage}`);
                    updateStatus('3D 实景模拟场景已加载', 'success');
                } else {
                    updateStatus('场景初始化完成，但未返回可显示画面', 'warning');
                }
            }

            updateCounters(sceneState);

            const info = document.getElementById('sceneInfo');
            if (info) {
                const sceneName = data.scene?.room_name || data.simulator?.scene || '场景';
                info.textContent = `${sceneName} · 3D实景模拟`;
            }

            renderVisibleObjects(data.simulator?.visible_objects || []);
            startSceneFramePolling();
        } else {
            updateStatus('初始化失败', 'danger');
        }
    } catch (e) {
        console.error('初始化失败:', e);
        updateStatus('网络错误', 'danger');
    }
}

function showFrame(base64) {
    const img = document.getElementById('sceneImage');
    const ph = document.getElementById('scenePlaceholder');
    if (!img) return;
    img.src = 'data:image/jpeg;base64,' + base64;
    img.style.display = 'block';
    if (ph) ph.style.display = 'none';
}

function showSceneImage(src) {
    const img = document.getElementById('sceneImage');
    const ph = document.getElementById('scenePlaceholder');
    if (!img || !src) return;
    img.src = src;
    img.style.display = 'block';
    if (ph) ph.style.display = 'none';
}

// ==================== 场景轮询（高频）====================
async function pollSceneFrame() {
    if (simulatorMode !== 'ai2thor') return;
    try {
        const resp = await fetch('/api/scene/frame');
        const data = await resp.json();
        if (data.success && data.frame_base64) {
            showFrame(data.frame_base64);
            renderVisibleObjects(data.visible_objects || []);
            if (data.scene) {
                const info = document.getElementById('sceneInfo');
                if (info) info.textContent = `${data.scene} · 3D实景`;
            }
            renderDynamicReceptacles(data.dynamic_receptacles || []);
        } else if (sceneState?.scene_image) {
            showSceneImage(`/static/images/scenes/${sceneState.scene_image}`);
        }
    } catch (e) {
        // 静默失败，不打印日志以减少噪音
    }
}

function startSceneFramePolling() {
    stopSceneFramePolling();
    sceneFramePoller = setInterval(pollSceneFrame, 500);
}

function stopSceneFramePolling() {
    if (sceneFramePoller) {
        clearInterval(sceneFramePoller);
        sceneFramePoller = null;
    }
}

// ==================== 3D 导航 ====================
async function navigateAI2THOR(action) {
    try {
        const armEl = document.getElementById('armStatus');
        if (armEl) { armEl.textContent = '3D导航中'; armEl.className = 'fw-bold text-warning'; }
        const resp = await fetch('/api/scene/navigate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action })
        });
        const data = await resp.json();
        if (data.success && data.frame_base64) {
            showFrame(data.frame_base64);
            renderVisibleObjects(data.visible_objects || []);
            if (armEl) {
                const pos = data.agent_pose?.position;
                armEl.textContent = pos ? `x:${pos.x.toFixed(2)} z:${pos.z.toFixed(2)}` : '待命';
                armEl.className = 'fw-bold text-success';
            }
        } else {
            if (armEl) { armEl.textContent = '导航失败'; armEl.className = 'fw-bold text-danger'; }
        }
    } catch (e) {
        console.error('AI2-THOR 导航失败:', e);
    }
}

// ==================== WASD 键盘控制 ====================
(function initKeyboardNav() {
    const keyMap = {
        'w': 'move_ahead', 'W': 'move_ahead',
        's': 'move_back',  'S': 'move_back',
        'a': 'rotate_left','A': 'rotate_left',
        'd': 'rotate_right','D': 'rotate_right',
        'ArrowUp': 'move_ahead',
        'ArrowDown': 'move_back',
        'ArrowLeft': 'rotate_left',
        'ArrowRight': 'rotate_right',
    };
    let navLock = false;
    document.addEventListener('keydown', async (e) => {
        const tag = document.activeElement.tagName;
        if (tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA') return;
        const action = keyMap[e.key];
        if (!action || simulatorMode !== 'ai2thor') return;
        if (navLock) return;
        e.preventDefault();
        navLock = true;
        await navigateAI2THOR(action);
        navLock = false;
    });
}());

// ==================== 完整流水线 ====================
async function runFullPipeline() {
    if (isRunning) return;
    if (!sceneState || !sceneState.is_initialized) {
        alert('请先初始化场景！');
        return;
    }
    isRunning = true;
    const btn = document.getElementById('btnRun');
    if (btn) { btn.disabled = true; btn.innerHTML = '<i class="bi bi-hourglass-split me-1"></i>执行中...'; }
    updateStatus('运行流水线...', 'warning');

    const logContainer = document.getElementById('cognitiveLog');
    const placeholder = document.getElementById('cognitivePlaceholder');
    if (logContainer) { logContainer.style.display = 'block'; }
    if (placeholder) placeholder.style.display = 'none';
    setPanelHTML('summaryPanel', '<div class="flow-empty">等待总结结果…</div>');
    setPanelHTML('decisionPanel', '<div class="flow-empty">等待决策结果…</div>');
    setPanelHTML('executionPanel', '<div class="flow-empty">等待执行结果…</div>');
    setPanelHTML('timelinePanel', '', null);
    renderPreferenceExamples();

    try {
        const snr = document.getElementById('snrSlider')?.value || 20;
        const drop = parseInt(document.getElementById('dropSlider')?.value || 0) / 100;
        const preset = getSelectedPreset();
        const llmModel = getSelectedLLMModel();
        const userPreferences = getUserPreferences();

        const resp = await fetch('/api/llm/full_pipeline', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ preset, user_preferences: userPreferences, snr_db: parseFloat(snr), drop_rate: drop, llm_model: llmModel })
        });
        const data = await resp.json();

        if (data.success) {
            // 展示日志
            for (const log of (data.pipeline_log || [])) {
                await displayLogEntry(log);
                await sleep(300);
            }

            renderSemanticComm({
                original_base64: data.original_base64,
                reconstructed_base64: data.reconstructed_base64,
                compression_ratio: data.pipeline_log?.find(x => x.stage === 'semantic_comm')?.data?.compression_ratio,
                encode_time_ms: data.pipeline_log?.find(x => x.stage === 'semantic_comm')?.data?.encode_time_ms,
                decode_time_ms: data.pipeline_log?.find(x => x.stage === 'semantic_comm')?.data?.decode_time_ms,
                total_time_ms: data.pipeline_log?.find(x => x.stage === 'semantic_comm')?.data?.total_time_ms,
                latent_shape: data.pipeline_log?.find(x => x.stage === 'semantic_comm')?.data?.latent_shape,
                vae_real: data.pipeline_log?.find(x => x.stage === 'semantic_comm')?.data?.vae_real
            });
            renderPEERNet(data.peernet_data || {}, data.peernet_stats || {});

            // 播放 AI2-THOR 帧序列
            if (data.ai2thor_trace && data.ai2thor_trace.length > 0) {
                for (const step of data.ai2thor_trace) {
                    if (step.frame_base64) showFrame(step.frame_base64);
                    await sleep(200);
                }
            }

            if (data.scene_state) {
                sceneState = data.scene_state;
                updateCounters(sceneState);
            }
            renderPlacedObjects(data.animations || []);

            updateStatus('流水线完成', 'success');
        } else {
            addLogEntry('error', '执行失败', data.error || '未知错误');
            updateStatus('流水线失败', 'danger');
        }
    } catch (e) {
        console.error('流水线执行失败:', e);
        updateStatus('网络错误', 'danger');
    }

    isRunning = false;
    if (btn) { btn.disabled = false; btn.innerHTML = '<i class="bi bi-play-fill me-1"></i>运行完整流水线'; }
}

// ==================== 单步执行 ====================
async function runStepByStep() {
    if (isRunning) return;
    if (!sceneState || !sceneState.is_initialized) {
        alert('请先初始化场景！');
        return;
    }
    const preset = getSelectedPreset();
    const llmModel = getSelectedLLMModel();
    const userPreferences = getUserPreferences();
    updateStatus('单步执行...', 'warning');
    try {
        const resp = await fetch('/api/llm/decide', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ preset, user_preferences: userPreferences, llm_model: llmModel })
        });
        const data = await resp.json();
        if (data.success && data.result) {
            const r = data.result;
            addLogEntry('decision', '单步推理结果',
                `系统说明：${r.reasoning || ''}<br>` +
                (r.commands || []).map(c =>
                    `<span class="badge bg-primary-subtle text-primary me-1">[动作原语] 将「${c.display_name || humanizeObjectName(c.item)}」移动至「${c.target_location}」 (${Math.round((c.confidence||0)*100)}%)</span>`
                ).join(' ')
            );
            updateStatus('单步推理完成', 'success');
        } else {
            addLogEntry('error', '决策失败', data.error || '未知错误');
            updateStatus('决策失败', 'danger');
        }
    } catch (e) {
        console.error('单步失败:', e);
        updateStatus('网络错误', 'danger');
    }
}

// ==================== 可见物体渲染 ====================
function renderVisibleObjects(objects) {
    const panel = document.getElementById('visibleObjectsPanel');
    const list = document.getElementById('visibleObjectsList');
    const count = document.getElementById('visibleObjectsCount');
    if (!panel || !list || !count) return;

    count.textContent = String(objects.length);
    list.innerHTML = '';
    panel.style.display = 'block';

    if (objects.length === 0) {
        const empty = document.createElement('span');
        empty.className = 'text-muted small';
        empty.textContent = '当前视野内暂无物体';
        list.appendChild(empty);
        return;
    }

    objects.forEach(obj => {
        const chip = document.createElement('span');
        const name = obj.display_name || humanizeObjectName(obj.name || obj.objectType || 'Object');
        const dist = obj.distance != null ? ` · ${obj.distance.toFixed(2)}m` : '';
        chip.className = 'badge rounded-pill bg-primary-subtle text-primary me-1 mb-1';
        chip.textContent = `${name}${dist}`;
        list.appendChild(chip);
    });
}

function renderDynamicReceptacles(receptacles) {
    const list = document.getElementById('placedObjectsList');
    if (!list || !Array.isArray(receptacles) || receptacles.length === 0) return;
    const previewId = 'dynamicReceptaclePreview';
    const old = document.getElementById(previewId);
    if (old) old.remove();

    const preview = document.createElement('div');
    preview.id = previewId;
    preview.className = 'small text-muted mb-2';
    const items = receptacles.slice(0, 6).map(rec => {
        const label = rec.label || rec.name || rec.objectType || 'unknown';
        const aliases = Array.isArray(rec.aliases) && rec.aliases.length > 0
            ? `（${rec.aliases.slice(0, 3).join(' / ')}）`
            : '';
        return `<div>• <strong>${label}</strong> ${aliases}</div>`;
    }).join('');
    preview.innerHTML = `<div style="padding:6px 8px;border:1px dashed #cbd5e1;border-radius:8px;background:#f8fafc">当前动态可放置点预览：${items}</div>`;
    list.parentNode.insertBefore(preview, list);
}


function renderPlacedObjects(items) {
    const list = document.getElementById('placedObjectsList');
    const count = document.getElementById('placedObjectsCount');
    if (!list || !count) return;

    const entries = Array.isArray(items) ? items.filter(Boolean) : [];
    count.textContent = String(entries.length);
    list.innerHTML = '';

    if (entries.length === 0) {
        const empty = document.createElement('span');
        empty.className = 'text-muted small';
        empty.textContent = '暂未记录已放置物体';
        list.appendChild(empty);
        return;
    }

    entries.forEach(item => {
        const chip = document.createElement('div');
        const name = item.display_name || humanizeObjectName(item.object_name || item.object_id || item.item);
        const loc = item.actual_location || item.target_location || item.target_container || '未知位置';
        const state = item.success ? '已完成' : '未完成';
        chip.className = `badge rounded-pill ${item.success ? 'bg-success-subtle text-success' : 'bg-danger-subtle text-danger'} me-1 mb-1`;
        chip.textContent = `${name} → ${loc} · ${state}`;
        list.appendChild(chip);
    });
}

function setPanelHTML(panelId, html, emptyText = '暂无内容') {
    const el = document.getElementById(panelId);
    if (!el) return;
    if (html) {
        el.innerHTML = html;
        return;
    }
    el.innerHTML = emptyText ? `<div class="flow-empty">${emptyText}</div>` : '';
}

function renderPreferenceExamples() {
    const prefs = getUserPreferences();
    const html = prefs.length > 0
        ? prefs.map(p => `<span class="pref-chip">已见示例：${p}</span>`).join('')
        : '<div class="flow-empty">当前未填写实时偏好，将使用预设规则。</div>';
    setPanelHTML('prefExamplesPanel', html);
}

function renderStructuredLog(log) {
    const result = log?.data?.result || {};
    if (log.stage === 'summarization') {
        renderPreferenceExamples();
        const rules = result.rules || [];
        const summary = result.summary || '系统已完成偏好规则总结';
        const sourceLabelMap = { preset: '【预设规则】', llm: '【LLM原生总结】', 'local-fallback': '【本地回退总结】' };
        const source = sourceLabelMap[result.source] || `【${result.source || '未知来源'}】`;
        const model = log.data?.model ? `<span class="text-muted" style="font-size:11px"> · 模型：${log.data.model} · 耗时 ${Math.round(log.data?.response_time_ms || 0)} ms</span>` : '';
        let html = `<div class="rule-line" style="margin-bottom:8px"><strong>认知摘要 ${source}：</strong>${summary}${model}</div>`;
        html += formatDiagnostics(result.diagnostics);
        if (rules.length > 0) {
            html += rules.map(r => {
                const kw = (r.keywords || []).join('、') || '-';
                const reasoning = r.reasoning ? `<div class="text-muted" style="font-size:11px;margin-top:2px;padding-left:12px">↳ 理由：${r.reasoning}</div>` : '';
                return `<div class="rule-line" style="border-left:3px solid #6366f1;padding-left:8px;margin-bottom:6px"><strong>${r.category || '未命名'}</strong> <span class="text-muted">（关键词：${kw}）</span> → <strong style="color:#059669">${r.target_location || '-'}</strong> <span class="badge bg-secondary-subtle text-secondary" style="font-size:10px">${r.action_type || 'pick_and_place'}</span>${reasoning}</div>`;
            }).join('');
        } else {
            html += '<div class="flow-empty">当前未提取到明确规则条目。</div>';
        }
        html += `<details style="margin-top:10px"><summary style="cursor:pointer;font-size:11px;color:#94a3b8">查看完整输出 JSON</summary><pre style="font-size:10px;background:#0f172a;color:#94a3b8;padding:8px;border-radius:6px;overflow:auto;max-height:200px;margin-top:4px">${JSON.stringify(result, null, 2)}</pre></details>`;
        setPanelHTML('summaryPanel', html, '等待总结结果…');
    } else if (log.stage === 'semantic_comm') {
        renderSemanticComm(log.data || {});
    } else if (log.stage === 'decision') {
        const commands = result.commands || [];
        const model = log.data?.model ? `<span class="text-muted" style="font-size:11px"> · 模型：${log.data.model} · 耗时 ${Math.round(log.data?.response_time_ms || 0)} ms</span>` : '';
        const source = result.source || result.diagnostics?.source || 'unknown';
        let html = `<div class="decision-line" style="margin-bottom:8px"><strong>决策推理来源：${source}${model}</strong><div style="white-space:pre-wrap;background:#f8fafc;border-left:3px solid #2563eb;padding:8px;border-radius:4px;margin-top:4px;font-size:12px">${result.reasoning || '未返回推理文本'}</div></div>`;
        html += formatDiagnostics(result.diagnostics);
        if (commands.length > 0) {
            html += commands.map((c, idx) => {
                const conf = Math.round((c.confidence || 0) * 100);
                const rule = c.matched_rule ? `<div class="text-muted" style="font-size:11px;margin-top:2px">↳ 匹配规则：${c.matched_rule}（类别：${c.item_category || '-'}）</div>` : '';
                const exclusion = c.why_not_other_locations ? `<div class="text-muted" style="font-size:11px;margin-top:2px">↳ 排他说明：${c.why_not_other_locations}</div>` : '';
                const loc = c.target_location || c.raw_target_location || '未解析';
                const locState = c.location_valid === false
                    ? `<div class="text-danger" style="font-size:11px;margin-top:2px">↳ 位置无效，未自动硬改。原始输出：${c.raw_target_location || '空'}</div>`
                    : `<div class="text-muted" style="font-size:11px;margin-top:2px">↳ 位置解析：${c.location_resolution || 'exact'}</div>`;
                return `<div class="decision-line" style="border-left:3px solid #2563eb;padding-left:8px;margin-bottom:6px"><strong>动作 ${idx + 1}：</strong>「${c.display_name || humanizeObjectName(c.item)}」→ <strong style="color:#059669">「${loc}」</strong> <span class="badge ${conf >= 80 ? 'bg-success-subtle text-success' : 'bg-warning-subtle text-warning'}" style="font-size:10px">置信度 ${conf}%</span> <span class="badge bg-primary-subtle text-primary" style="font-size:10px">${c.action_primitive || 'pick_and_place'}</span>${rule}${exclusion}${locState}</div>`;
            }).join('');
        } else {
            html += '<div class="flow-empty">当前没有可执行指令。</div>';
        }
        html += `<details style="margin-top:10px"><summary style="cursor:pointer;font-size:11px;color:#94a3b8">查看完整输出 JSON</summary><pre style="font-size:10px;background:#0f172a;color:#94a3b8;padding:8px;border-radius:6px;overflow:auto;max-height:200px;margin-top:4px">${JSON.stringify(result, null, 2)}</pre></details>`;
        setPanelHTML('decisionPanel', html, '等待决策结果…');
    } else if (log.stage === 'execution') {
        const animations = log.data?.animations || [];
        let html = `<div class="exec-line" style="margin-bottom:8px"><strong>执行摘要：</strong>${log.data?.summary_text || `机械臂已执行 ${log.data?.animations_count || 0} 项任务。`} <span class="badge bg-secondary-subtle text-secondary" style="font-size:10px">后端：${log.data?.backend || 'unknown'}</span></div>`;
        if (animations.length > 0) {
            html += animations.map((a, idx) => {
                const ok = a.success ? '✅' : '❌';
                const actualLoc = a.actual_location || '-';
                const targetLoc = a.target_location || a.target_container || '-';
                const pickup = a.pickup_success ? '成功' : '失败';
                const place = a.place_success ? '成功' : '失败';
                const matched = a.matched_receptacle || null;
                const matchedLabel = matched ? (matched.label || matched.name || matched.objectType || '-') : '-';
                const matchedObjectId = matched?.objectId ? ` ｜ ${matched.objectId}` : '';
                const matchedAliases = matched && Array.isArray(matched.aliases) && matched.aliases.length > 0
                    ? `<div class="text-muted" style="font-size:11px;margin-top:2px">↳ 匹配别名：${matched.aliases.slice(0, 4).join(' / ')}</div>`
                    : '';
                const locInfo = actualLoc !== '-' && actualLoc !== targetLoc
                    ? `<div class="text-muted" style="font-size:11px;margin-top:2px">↳ LLM目标：${targetLoc} → 实际放置：${actualLoc}</div>`
                    : `<div class="text-muted" style="font-size:11px;margin-top:2px">↳ LLM目标：${targetLoc}</div>`;
                const matchedInfo = matched
                    ? `<div class="text-muted" style="font-size:11px;margin-top:2px">↳ 执行匹配：${matchedLabel}${matchedObjectId}</div>`
                    : `<div class="text-warning" style="font-size:11px;margin-top:2px">↳ 执行匹配：未命中 receptacle</div>`;
                const statusInfo = `<div class="text-muted" style="font-size:11px;margin-top:2px">↳ 抓取：${pickup} ｜ 放置：${place}</div>`;
                const errorInfo = a.error ? `<div class="text-danger" style="font-size:11px;margin-top:2px">↳ 失败原因：${a.error}</div>` : '';
                const explain = a.explanation ? `<div class="text-muted" style="font-size:11px;margin-top:2px">↳ ${a.explanation}</div>` : '';
                return `<div class="exec-line" style="border-left:3px solid ${a.success ? '#059669' : '#dc2626'};padding-left:8px;margin-bottom:6px">${ok} <strong>动作 ${idx+1}：</strong>将「${a.display_name || humanizeObjectName(a.object_name || a.object_id)}」处理到「${actualLoc !== '-' ? actualLoc : targetLoc}」${locInfo}${matchedInfo}${matchedAliases}${statusInfo}${errorInfo}${explain}</div>`;
            }).join('');
        } else {
            html += '<div class="flow-empty">等待执行结果…</div>';
        }
        setPanelHTML('executionPanel', html, '等待执行结果…');
    }
}

function renderSemanticComm(data) {
    const origImg = document.getElementById('semanticOriginalImage');
    const reconImg = document.getElementById('semanticReconstructedImage');
    const origPh = document.getElementById('semanticOriginalPlaceholder');
    const reconPh = document.getElementById('semanticReconstructedPlaceholder');
    if (origImg && data.original_base64) {
        origImg.src = `data:image/jpeg;base64,${data.original_base64}`;
        origImg.style.display = 'block';
        if (origPh) origPh.style.display = 'none';
    }
    if (reconImg && data.reconstructed_base64) {
        reconImg.src = `data:image/jpeg;base64,${data.reconstructed_base64}`;
        reconImg.style.display = 'block';
        if (reconPh) reconPh.style.display = 'none';
    }
    const setText = (id, value) => {
        const el = document.getElementById(id);
        if (el) el.textContent = value;
    };
    setText('metricCompression', `${data.compression_ratio ?? '--'}x`);
    setText('metricEncode', data.encode_time_ms != null ? `${data.encode_time_ms} ms` : '--');
    setText('metricDecode', data.decode_time_ms != null ? `${data.decode_time_ms} ms` : '--');
    setText('metricTotal', data.total_time_ms != null ? `${data.total_time_ms} ms` : '--');
    setText('metricLatent', Array.isArray(data.latent_shape) && data.latent_shape.length ? data.latent_shape.join('×') : '--');
    setText('metricVaeMode', data.vae_real ? '真实VAE' : 'Fallback');
    const insight = document.getElementById('semanticInsight');
    if (insight) {
        insight.textContent = `当前压缩率 ${data.compression_ratio ?? '--'}x，SNR=${data.snr_db ?? '--'} dB，丢包率=${data.drop_rate != null ? Math.round(data.drop_rate * 100) : '--'}%。即使链路受扰动，系统仍尝试保留可用于决策的高层视觉语义。`;
    }
}

function updateMiniMetric(id, value) {
    const el = document.getElementById(id);
    if (el) el.textContent = value;
}

function ensureChart(chartRef, canvasId, datasets, labels, yTitle) {
    const ctx = document.getElementById(canvasId)?.getContext('2d');
    if (!ctx || typeof Chart === 'undefined') return chartRef;
    if (chartRef) {
        chartRef.data.labels = labels;
        chartRef.data.datasets[0].data = datasets[0].data;
        chartRef.data.datasets[1].data = datasets[1].data;
        chartRef.update();
        return chartRef;
    }
    return new Chart(ctx, {
        type: 'line',
        data: { labels, datasets },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { position: 'top' } },
            scales: { y: { title: { display: true, text: yTitle } } }
        }
    });
}

function renderPEERNet(data = {}, stats = {}) {
    const labels = data.labels || [];
    latencyChart = ensureChart(latencyChart, 'latencyChart', [
        { label: '语义传输延迟', data: data.semantic_latency || [], borderColor: '#2563eb', backgroundColor: 'rgba(37,99,235,.12)', tension: 0.35, fill: false },
        { label: '传统图像延迟', data: data.traditional_latency || [], borderColor: '#dc2626', backgroundColor: 'rgba(220,38,38,.12)', tension: 0.35, fill: false }
    ], labels, 'Latency (ms)');
    throughputChart = ensureChart(throughputChart, 'throughputChart', [
        { label: '语义吞吐量', data: data.semantic_throughput || [], borderColor: '#059669', backgroundColor: 'rgba(5,150,105,.12)', tension: 0.35, fill: false },
        { label: '传统图像吞吐量', data: data.traditional_throughput || [], borderColor: '#7c3aed', backgroundColor: 'rgba(124,58,237,.12)', tension: 0.35, fill: false }
    ], labels, 'KB/s');

    updateMiniMetric('peerSemanticLatency', stats.semantic?.avg_latency_ms != null ? `${stats.semantic.avg_latency_ms} ms` : '--');
    updateMiniMetric('peerTraditionalLatency', stats.traditional?.avg_latency_ms != null ? `${stats.traditional.avg_latency_ms} ms` : '--');
    updateMiniMetric('peerSpeedup', stats.speedup != null ? `${stats.speedup}x` : '--');
    updateMiniMetric('peerSnr', data.current_snr_db != null ? `${data.current_snr_db} dB` : '--');
    updateMiniMetric('peerDrop', data.current_drop_rate != null ? `${Math.round(data.current_drop_rate * 100)}%` : '--');
    const insight = document.getElementById('peernetInsight');
    if (insight) {
        insight.textContent = `当前语义平均延迟 ${stats.semantic?.avg_latency_ms ?? '--'} ms，传统图像平均延迟 ${stats.traditional?.avg_latency_ms ?? '--'} ms，综合加速比 ${stats.speedup ?? '--'}x。弱网越明显，这组对比越能体现语义通信优势。`;
    }
}

function resetSemanticAndPEERNet() {
    ['semanticOriginalImage', 'semanticReconstructedImage'].forEach(id => {
        const img = document.getElementById(id);
        if (img) { img.removeAttribute('src'); img.style.display = 'none'; }
    });
    ['semanticOriginalPlaceholder', 'semanticReconstructedPlaceholder'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.style.display = 'grid';
    });
    ['metricCompression','metricEncode','metricDecode','metricTotal','metricLatent','metricVaeMode','peerSemanticLatency','peerTraditionalLatency','peerSpeedup','peerSnr','peerDrop'].forEach(id => updateMiniMetric(id, '--'));
    const semanticInsight = document.getElementById('semanticInsight');
    if (semanticInsight) semanticInsight.textContent = '等待语义通信结果，用于展示“原始图像 vs 重建图像”的语义保持能力。';
    const peernetInsight = document.getElementById('peernetInsight');
    if (peernetInsight) peernetInsight.textContent = '等待性能数据，用于展示语义通信在弱网下的稳定性优势。';
    if (latencyChart) { latencyChart.data.labels = []; latencyChart.data.datasets.forEach(d => d.data = []); latencyChart.update(); }
    if (throughputChart) { throughputChart.data.labels = []; throughputChart.data.datasets.forEach(d => d.data = []); throughputChart.update(); }
}

// ==================== 日志展示 ====================
function displayLogEntry(log) {
    return new Promise(resolve => {
        const stageNames = {
            'init': '场景初始化',
            'summarization': '认知对齐结果',
            'semantic_comm': '语义通信摘要',
            'decision': '决策融合结果',
            'execution': '动作原语执行反馈',
            'error': '异常信息'
        };
        const stageColors = {
            'init': 'success',
            'summarization': 'secondary',
            'semantic_comm': 'purple',
            'decision': 'info',
            'execution': 'primary',
            'error': 'danger'
        };

        const title = stageNames[log.stage] || log.stage;
        const color = stageColors[log.stage] || 'secondary';
        const result = log?.data?.result || {};
        let content = '';

        if (log.stage === 'summarization') {
            const prefs = getUserPreferences();
            content = '';
            if (prefs.length > 0) {
                content += '<div class="mb-2">' + prefs.map(p =>
                    `<span class="badge bg-warning-subtle text-dark me-1 mb-1">用户示例：${p}</span>`
                ).join('') + '</div>';
            }
            content += (result.summary || log.step || '系统已完成偏好规则总结');
        } else if (log.stage === 'semantic_comm' && log.data) {
            const ratio = log.data.compression_ratio ?? '--';
            content = `语义压缩与传输已完成；当前压缩比约为 ${ratio}x。`;
        } else if (log.stage === 'decision') {
            const reasoning = result.reasoning || '未返回推理文本';
            const commands = result.commands || [];
            content = `系统说明：${reasoning}`;
            if (commands.length > 0) {
                content += '<div class="mt-2">' + commands.map(c =>
                    `<span class="badge bg-primary-subtle text-primary me-1 mb-1">动作原语：将「${c.display_name || humanizeObjectName(c.item)}」放置至「${c.target_location}」 (${Math.round((c.confidence || 0) * 100)}%)</span>`
                ).join('') + '</div>';
            }
        } else if (log.stage === 'execution' && log.data) {
            const count = log.data.animations_count || 0;
            const backend = log.data.backend || 'unknown';
            content = `${log.data.summary_text || `机械臂已执行 ${count} 项任务。`} · 执行后端: ${backend}`;
            const animations = log.data.animations || [];
            if (animations.length > 0) {
                content += '<div class="mt-2">' + animations.map((a, idx) => {
                    const ok = a.success ? '✅' : '❌';
                    return `<div class="small mb-1">${ok} 动作 ${idx + 1}：将「${a.display_name || humanizeObjectName(a.object_name || a.object_id || '未知物体')}」放置至「${a.target_container || a.target_location || '目标位置'}」</div>`;
                }).join('') + '</div>';
            }
        } else if (log.message) {
            content = log.message;
        } else if (log.step) {
            content = log.step;
        }

        renderStructuredLog(log);
        addLogEntry(color, title, content);
        resolve();
    });
}

function addLogEntry(color, title, content) {
    const container = document.getElementById('timelinePanel');
    if (!container) return;
    const entry = document.createElement('div');
    entry.className = 'terminal-entry';
    entry.innerHTML = `<div><strong class="text-${color === 'purple' ? 'warning' : color}">[${title}]</strong></div><div class="small mt-1">${content}</div>`;
    container.appendChild(entry);
    container.scrollTop = container.scrollHeight;
}

// ==================== 场景重置 ====================
async function resetSceneState(evt) {
    if (!sceneState || !sceneState.is_initialized) {
        alert('请先初始化场景！');
        return;
    }
    const btn = evt?.target?.closest('button') || null;
    if (btn) { btn.disabled = true; btn.innerHTML = '<i class="bi bi-hourglass-split me-1"></i>重置中...'; }
    updateStatus('正在重置场景...', 'warning');
    try {
        const resp = await fetch('/api/scene/reset', { method: 'POST' });
        const data = await resp.json();
        if (data.success) {
            sceneState = data.scene;
            updateCounters(sceneState);
            if (data.frame_base64) showFrame(data.frame_base64);
            renderVisibleObjects(data.visible_objects || []);
            updateStatus('场景已重置', 'success');
        } else {
            updateStatus('重置失败', 'danger');
        }
    } catch (e) {
        console.error('重置失败:', e);
        updateStatus('网络错误', 'danger');
    }
    if (btn) { btn.disabled = false; btn.innerHTML = '<i class="bi bi-arrow-counterclockwise"></i> 重置场景'; }
}

// ==================== 系统重置 ====================
async function resetSystem() {
    try {
        await fetch('/api/system/reset', { method: 'POST' });
    } catch (e) { /* ignore */ }
        sceneState = null;
    simulatorMode = 'ai2thor';
    stopSceneFramePolling();
    currentTargetItem = null;
    currentTargetLocation = null;

    const img = document.getElementById('sceneImage');
    if (img) img.style.display = 'none';
    const ph = document.getElementById('scenePlaceholder');
    if (ph) ph.style.display = 'flex';
    const vp = document.getElementById('visibleObjectsPanel');
    if (vp) vp.style.display = 'none';
    const vl = document.getElementById('visibleObjectsList');
    if (vl) vl.innerHTML = '';
    const vc = document.getElementById('visibleObjectsCount');
    if (vc) vc.textContent = '0';
    const cl = document.getElementById('cognitiveLog');
    if (cl) { cl.style.display = 'none'; }
    setPanelHTML('prefExamplesPanel', '<div class="flow-empty">等待输入实时偏好示例…</div>');
    setPanelHTML('summaryPanel', '<div class="flow-empty">等待总结结果…</div>');
    setPanelHTML('decisionPanel', '<div class="flow-empty">等待决策结果…</div>');
    setPanelHTML('executionPanel', '<div class="flow-empty">等待执行结果…</div>');
    setPanelHTML('timelinePanel', '', null);
    renderPreferenceExamples();
    resetSemanticAndPEERNet();
    const cp = document.getElementById('cognitivePlaceholder');
    if (cp) cp.style.display = 'block';
    const info = document.getElementById('sceneInfo');
    if (info) info.textContent = '未加载';
    const arm = document.getElementById('armStatus');
    if (arm) { arm.textContent = '待命'; arm.className = 'fw-bold text-success'; }
        updateCounters({ placed_objects: 0, total_objects: 0, step_count: 0 });
        updateStatus('系统已重置', 'secondary');
}

// ==================== 辅助函数 ====================
function updateStatus(text, color) {
    const el = document.getElementById('systemStatus');
    if (!el) return;
    const colorMap = {
        success: '#059669', warning: '#d97706', danger: '#dc2626', secondary: '#64748b'
    };
    el.innerHTML = `<i class="bi bi-circle-fill" style="font-size:8px;color:${colorMap[color] || '#64748b'}"></i><span>${text}</span>`;
}

function updateCounters(state) {
    const pc = document.getElementById('placedCount');
    const tc = document.getElementById('totalCount');
    const sc = document.getElementById('stepCount');
    if (pc) pc.textContent = state.placed_objects || 0;
    if (tc) tc.textContent = state.total_objects || 0;
    if (sc) sc.textContent = state.step_count || 0;
}

function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}
