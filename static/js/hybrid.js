/* Hybrid is read-only: the saved diagnosis is never replaced by this report. */
(() => {
  'use strict';
  const app = document.querySelector('#hybrid-app');
  if (!app) return;
  const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const labels = {ok:'Выполнено',insufficient_data:'Недостаточно данных',unavailable:'Недоступен',error:'Ошибка механизма',invalid_input:'Некорректный ввод',unknown_class:'Неизвестный класс ML',input_unrepresentable:'Ввод нельзя однозначно представить в ML',agreement:'Совпадение с лидирующей гипотезой',overlap_with_different_leader:'Пересечение при разных лидерах',disagreement:'Расхождение',not_comparable:'Сопоставление невозможно',completed:'Сопоставление выполнено',partial:'Частичный результат',emergency_assessment:'Требуется неотложная оценка',no_detected_alert_not_safety_confirmation:'Сигналы не выявлены; безопасность не подтверждена',review_restrictions:'Проверьте ограничения лечения',review_risk_context:'Уточните контекст риска'};
  const tr = v => labels[v] || v;
  const warningText = w => ({
    educational_only: 'Поддержка принятия решений. Результат не является клиническим заключением. Баллы Prolog и класс ML не являются клиническими вероятностями. ML не исключает гипотезы и не отменяет предупреждения Prolog.',
    low_ml_quality: 'Модель этапа 12 имеет низкое качество и выраженное переобучение. Обучалась на сгенерированных данных; клинической валидации нет.'
  }[w.code] || w.message);
  const list = values => values.length ? '<ul>'+values.map(v=>'<li>'+esc(v)+'</li>').join('')+'</ul>' : '<p class="muted">Нет в этом сопоставлении</p>';
  const json = value => '<pre>'+esc(JSON.stringify(value,null,2))+'</pre>';
  function render(report) {
    const p = report.engines.prolog, m = report.engines.ml, c = report.comparison, safety = report.safety;
    const quality = m.quality.status === 'available' ? `<p>Модель: ${esc(m.quality.model)}. Accuracy тестового набора: ${Number(m.quality.test_accuracy).toFixed(4)}; macro-F1: ${Number(m.quality.test_f1_macro).toFixed(4)}.</p>` : '<p>Отчёт качества данной модели недоступен.</p>';
    app.innerHTML = `<section class="warning" role="alert" id="hybrid-safety"><h2>Предупреждения безопасности Prolog</h2><strong>${esc(safety ? tr(safety.priority) : 'Оценка безопасности недоступна — безопасность не установлена')}</strong><p>ML не изменяет этот раздел. Безопасность лечения не установлена; отсутствие известного противопоказания не подтверждает безопасность.</p>${safety ? `<details><summary>Все исходные предупреждения, риски и ограничения</summary>${json(safety)}</details>` : ''}</section>
    <section class="panel"><h2>${esc(tr(c.status))}</h2><p>${esc(c.status === 'agreement' ? 'Класс ML совпал с одной из лидирующих обоснованных гипотез Prolog. Совпадение не является независимым клиническим подтверждением: ML обучен по сгенерированным профилям той же базы. Порядок Prolog и предупреждения безопасности сохранены.' : report.explanation)}</p><p>Состояние отчёта: ${esc(tr(report.status))}.</p></section>
    <div class="hybrid-engines"><section class="panel" id="hybrid-prolog"><h2>Результат Prolog</h2><p>${esc(tr(p.status))}</p><p>Гипотезы с основаниями по статусам Prolog:</p>${list(c.prolog_candidates)}<p>Лидеры среди них:</p>${list(c.prolog_leaders)}</section>
    <section class="panel" id="hybrid-ml"><h2>Результат ML</h2><p>${esc(tr(m.status))}</p>${m.result?.class_id ? `<strong>${esc(m.result.label || m.result.class_id)}</strong>` : ''}${quality}<p><strong>Низкое качество и выраженное переобучение. Модель обучена на сгенерированных данных.</strong> Результат не является клинической вероятностью.</p><details><summary>Потери при подготовке входа ML</summary>${json(m.projection_notes)}</details><a href="/ml">Результаты обучения и ограничения</a></section></div>
    <section class="panel" id="hybrid-comparison"><h2>Совпадения и расхождения</h2>${!c.comparable ? '<p>Хотя бы одному механизму не хватает данных или он недоступен. Перечни ниже отражают лишь доступные результаты.</p>' : ''}<h3>Совпадающие гипотезы</h3>${list(c.matched)}<h3>Только Prolog: есть положительные основания</h3>${list(c.prolog_only)}<h3>Только ML: дополнительное расхождение</h3>${list(c.ml_only)}<p>«Только ML» означает отсутствие положительных оснований Prolog, а не отсутствие строки в полном справочном ранжировании. Класс ML не добавляется в основной список и не исключает его строки.</p></section>
    <section class="panel"><h2>Полный исходный порядок Prolog</h2><div class="hybrid-table"><table><thead><tr><th>Ранг</th><th>Заболевание</th><th>Балл соответствия</th><th>Статус данных Prolog</th></tr></thead><tbody>${report.primary_ranking.map(h=>`<tr><td>${esc(h.rank ?? '—')}</td><td>${esc(h.disease)}</td><td>${esc(h.score ?? 'Не определён')}</td><td>${esc(h.data_status)}</td></tr>`).join('')}</tbody></table></div><details><summary>Исходный отчёт Prolog: основания, противоречия и вопросы</summary>${json(p.result)}</details></section>
    <section class="panel"><h2>Предупреждения и объяснение объединения</h2>${list(report.warnings.map(warningText))}</section>`;
    if (report.context) {
      document.querySelector('#hybrid-context').textContent = 'Повторная оценка сохранённого ввода по текущим знаниям и модели. Исторический результат не изменён.';
      document.querySelector('#hybrid-input').value = JSON.stringify(report.context.input_snapshot, null, 2);
    }
  }
  async function run(url, options) {
    const error = document.querySelector('#hybrid-error');
    error.hidden = true; app.setAttribute('aria-busy','true');
    document.querySelector('#hybrid-form button').disabled = true;
    app.replaceChildren();
    try {
      const response = await fetch(url, options);
      const data = await response.json();
      if (!data.engines) throw new Error(data.error?.message || 'Не удалось получить гибридный отчёт');
      render(data);
    } catch (e) { error.textContent = e.message; error.hidden = false; }
    finally { app.setAttribute('aria-busy','false'); document.querySelector('#hybrid-form button').disabled = false; }
  }
  document.querySelector('#hybrid-form').onsubmit = e => {
    e.preventDefault();
    document.querySelector('#hybrid-context').textContent = 'Отдельный случай; данные не сохраняются в историю.';
    run('/api/hybrid/diagnose',{method:'POST',headers:{'Content-Type':'application/json'},body:document.querySelector('#hybrid-input').value});
  };
  const encounter = new URLSearchParams(location.search).get('encounter');
  if (encounter) {
    document.querySelector('#hybrid-context').textContent = 'Загрузка сохранённого ввода для повторной оценки…';
    run('/api/encounters/'+encodeURIComponent(encounter)+'/hybrid');
  }
})();
