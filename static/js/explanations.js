/* Explanations are rendered from ExplanationService; no rule or score calculations. */
'use strict';

function explanationCitations(citations) {
  if (!citations?.length) return '';
  return `<div class="explanation-citations">${citations.map(c => {
    const links = c.sources.map(s => {
      const label = `${s.title} · ${s.locator}`;
      return /^https?:\/\//i.test(s.url)
        ? `<a href="${esc(s.url)}" target="_blank" rel="noopener noreferrer">${esc(label)}</a>`
        : `<span>${esc(label)}</span>`;
    });
    return `<div><code>${esc(c.assertion_id)}</code> · ${links.join('; ') || 'Источник для этой версии недоступен'}</div>`;
  }).join('')}</div>`;
}

function explanationEvidence(rows) {
  if (!rows.length) return '<p class="muted">В отчёте нет таких оснований.</p>';
  return `<ul class="explanation-evidence">${rows.map(r => `<li><strong>${esc(r.text)}</strong>
    <p class="muted">${esc(r.note || '')}</p>${r.metadata?.length ? `<p>${esc(r.metadata.map(term).join('; '))}</p>` : ''}
    ${explanationCitations(r.sources)}</li>`).join('')}</ul>`;
}

function explanationScore(score) {
  return `<h3>Как сформирован балл соответствия</h3>
    <p>${esc(score.formula)} Балл: <strong>${number(score.value)}</strong>.
    ${score.denominator == null ? '' : `Сумма пределов групп: ${number(score.denominator)}.`}</p>
    <p class="muted">${esc(score.feature_note)}</p>
    ${!score.decomposition_available ? '<p class="education">Дополнительная числовая детализация недоступна для этой версии. Вклады групп взяты из сохранённого отчёта.</p>' : ''}
    <div class="table-scroll"><table class="explanation-score"><thead><tr><th>Группа</th><th>Предел</th><th>Вклад группы</th><th>Вес известных данных</th></tr></thead>
    <tbody>${score.groups.map(g => `<tr><td>${esc(g.name || g.group_id || 'Неизвестная схема')}</td><td>${number(g.cap)}</td><td>${number(g.contribution)}</td><td>${number(g.known_weight)}</td></tr>`).join('')}</tbody></table></div>
    <h3>Вклад отдельных признаков</h3><div class="table-scroll"><table class="explanation-features"><thead><tr><th>Признак и состояние</th><th>Вес</th><th>Вклад в группу</th><th>Вклад в балл</th></tr></thead>
    <tbody>${score.groups.flatMap(g => (g.features || []).map(f => `<tr><td>${esc(f.name)} — ${esc(tr(f.state))}${explanationCitations(f.sources)}</td><td>${number(f.weight)}</td><td>${number(f.group_contribution)}</td><td>${number(f.score_contribution)}</td></tr>`)).join('') || '<tr><td colspan="4">Нет использованных признаков. Неизвестные и конфликтные данные не становятся отрицательными.</td></tr>'}</tbody></table></div>
    <p>Покрытие профиля: ${number(score.coverage)}%. Заполненность выраженности и длительности использованных признаков: ${number(score.metadata_completeness)}%.</p>`;
}

function explanationLabs(labs) {
  return `<h3>Какие лабораторные данные учтены</h3><p class="muted">${esc(labs.note)}</p>
    ${labs.items.map(item => `<details class="explanation-lab"><summary>${esc(item.name || item.text)} · ${esc(tr(item.analyte_id))}: ${esc(item.text)}</summary>
      ${item.rows?.length ? list(item.rows.map(row => row.text)) : '<p class="muted">Исходных результатов для этой мишени нет.</p>'}
      ${explanationCitations(item.sources)}</details>`).join('') || '<p>Лабораторных оснований нет.</p>'}
    ${labs.extra.length ? `<p>Дополнительные основания панели: ${esc(labs.extra.map(term).join('; '))}${explanationCitations(labs.sources)}</p>` : ''}`;
}

function explanationHypothesis(h) {
  return `<summary>Почему предложена гипотеза</summary>${list(h.why)}
    <div class="two-columns"><div><h3>Подтверждающие признаки</h3>${explanationEvidence(h.supporting)}</div>
    <div><h3>Противоречащие признаки</h3>${explanationEvidence(h.contradicting)}</div></div>
    <h3>Противоречивые наблюдения</h3>${explanationEvidence(h.conflicts)}
    <h3>Какие данные отсутствуют</h3>${explanationEvidence(h.missing)}
    ${explanationScore(h.score)}${explanationLabs(h.laboratory)}
    <h3>Правила, связанные с гипотезой</h3>
    ${h.chain_node_ids.length ? `<p>${h.chain_node_ids.map(id => `<a class="explanation-step-link" href="#${esc(id)}">${esc(id.replace('step-', 'Шаг '))}</a>`).join(' · ')}</p>` : '<p class="muted">Связанных производных заключений в отчёте нет.</p>'}`;
}

function explanationChain(nodes) {
  return nodes.map(n => `<li id="${esc(n.id)}" class="explanation-node" tabindex="-1"><details>
    <summary>Шаг ${n.order} · ${esc(n.rule_name)} <code>${esc(n.rule_id)}</code></summary>
    <p><strong>Заключение:</strong> ${esc(n.text)}</p><h4>Использованные факты</h4>
    <ul>${n.facts.map(f => `<li>${esc(f.text)}${explanationCitations(f.sources)}</li>`).join('')}</ul>
    ${n.dependencies.length ? `<p>Предшествующие заключения: ${n.dependencies.map(d => d.node_id ? `<a class="explanation-step-link" href="#${esc(d.node_id)}">${esc(d.node_id.replace('step-', 'Шаг '))}</a>` : 'Ссылка в протоколе не найдена').join(' · ')}</p>` : '<p class="muted">Шаг опирается на исходные данные и связи базы, без производных предпосылок.</p>'}
    ${explanationCitations(n.sources)}<details><summary>Исходное доказательство Prolog</summary><pre>${esc(JSON.stringify(n.raw, null, 2))}</pre></details>
    </details></li>`).join('');
}

function explanationSafety(safety) {
  const rows = safety.warnings;
  const active = rows.filter(w => w.category === 'alerts' ||
    (w.category === 'restrictions' && ['triggered', 'conflicting'].includes(w.raw.details[2])));
  const visible = active.length ? `<div class="explanation-safety-active">${active.map(w => `<p><strong>${esc(w.text)}</strong></p>${explanationCitations(w.sources)}`).join('')}</div>` : '';
  return visible + `<details><summary>Причины предупреждений, хронические состояния и ограничения</summary>
    <p>${esc(safety.note)}</p>${rows.map(w => `<article class="explanation-warning"><p>${esc(w.text)}</p>
      ${['unknown', 'conflicting', 'context_unresolved'].includes(w.raw.details[2]) ? '<p class="muted">Требуется уточнение указанных условий; неопределённость не подтверждает безопасность.</p>' : ''}
      ${explanationCitations(w.sources)}</article>`).join('') || '<p>Предупреждения в отчёте отсутствуют. Это не подтверждает безопасность.</p>'}</details>`;
}

async function loadExplanation(encounter) {
  const id = encounter.id;
  let host = document.querySelector('#decision-explanation');
  if (!host) {
    host = document.createElement('section');
    host.id = 'decision-explanation';
    host.className = 'panel';
    app.querySelector('.warning').insertAdjacentElement('afterend', host);
  }
  host.setAttribute('aria-busy', 'true');
  host.innerHTML = '<p role="status">Загрузка подробных объяснений…</p>';
  try {
    const data = await api('/encounters/' + encodeURIComponent(id) + '/explanation');
    if (!host.isConnected || new URLSearchParams(location.search).get('encounter') !== id) return;
    host.innerHTML = `<h2>Как получен результат</h2><p>${esc(data.status_text)}. Полнота введённых симптомов:
      ${number(data.input_completeness.percent)}% (${data.input_completeness.known} из ${data.input_completeness.total}).</p>
      <p class="${data.source_context === 'matching' ? 'muted' : 'education'}">${esc(data.source_note)}</p>
      <p>${esc(data.uncertainty.note)}</p><details class="explanation-limitations"><summary>Ограничения оценки и неопределённость</summary>${list(data.limitations)}
      ${data.unassigned_labs.length ? `<p>Введённые анализы вне лабораторных оснований профилей:</p><pre>${esc(JSON.stringify(data.unassigned_labs, null, 2))}</pre>` : ''}</details>
      <details id="inference-chain"><summary>Подробная цепочка логического вывода · ${data.chain.length} заключений</summary>
      <p class="muted">Порядок сохранённых заключений. Раундов вывода: ${data.rounds}. Схемы прямого вывода формируют кандидатов и предупреждения; числовой рейтинг рассчитан отдельно по профилям.</p>
      <ol class="explanation-chain">${explanationChain(data.chain) || '<li>Производных заключений нет.</li>'}</ol></details>`;
    data.hypotheses.forEach((h, i) => {
      const card = app.querySelectorAll('.hypothesis')[i];
      if (card) card.querySelector('details').innerHTML = explanationHypothesis(h);
    });
    const warning = app.querySelector('.warning');
    warning.innerHTML = `<h2>Предупреждения безопасности</h2><strong>${esc(data.safety.text.charAt(0).toUpperCase()+data.safety.text.slice(1))}</strong>
      <p>Безопасность лечения не установлена. Отсутствие известного противопоказания не означает безопасность.</p>
      <div class="explanation-safety">${explanationSafety(data.safety)}</div>`;
    app.querySelectorAll('.explanation-step-link').forEach(link => link.addEventListener('click', event => {
      event.preventDefault();
      const target = document.getElementById(link.hash.slice(1));
      if (!target) return;
      document.querySelector('#inference-chain').open = true;
      target.querySelector('details').open = true;
      target.scrollIntoView({block: 'center'});
      target.focus({preventScroll: true});
    }));
    host.dataset.loaded = 'true';
  } catch (error) {
    host.innerHTML = `<p role="alert" class="error">Подробные объяснения не загружены: ${esc(error.message)} Сохранённый результат доступен выше и ниже.</p><button class="secondary" id="retry-explanation">Повторить загрузку объяснений</button>`;
    host.querySelector('button').onclick = () => loadExplanation(encounter);
  } finally {
    host.setAttribute('aria-busy', 'false');
  }
}
