// 留言版：匿名、無需登入、即時發佈
(() => {
  const form = document.getElementById('gb-form');
  const list = document.getElementById('gb-list');
  const status = document.getElementById('gb-status');
  const submit = document.getElementById('gb-submit');
  if (!form || !list) return;

  const setStatus = (text, tone = '') => {
    if (!status) return;
    status.textContent = text;
    status.dataset.tone = tone;
  };

  const formatTime = (iso) => {
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return '';
    return date.toLocaleString('zh-HK', { dateStyle: 'medium', timeStyle: 'short' });
  };

  const renderItem = (entry) => {
    const article = document.createElement('article');
    article.className = 'gb-item';

    const head = document.createElement('div');
    head.className = 'gb-item__head';

    const name = document.createElement('span');
    name.className = 'gb-item__name';
    name.textContent = entry.name || '匿名';

    const time = document.createElement('time');
    time.className = 'gb-item__time';
    time.dateTime = entry.created_at || '';
    time.textContent = formatTime(entry.created_at);

    const body = document.createElement('p');
    body.className = 'gb-item__msg';
    body.textContent = entry.message || '';

    head.append(name, time);
    article.append(head, body);
    return article;
  };

  const renderEmpty = (text) => {
    const empty = document.createElement('p');
    empty.className = 'gb-empty';
    empty.textContent = text;
    list.replaceChildren(empty);
  };

  const render = (messages) => {
    if (!Array.isArray(messages) || messages.length === 0) {
      renderEmpty('仲未有留言，做第一個啦。');
      return;
    }
    list.replaceChildren(...messages.map(renderItem));
  };

  const load = async () => {
    try {
      const response = await fetch('/api/guestbook', { headers: { accept: 'application/json' } });
      const data = await response.json();
      if (!response.ok || !data.ok) throw new Error(data.error || 'load_failed');
      render(data.messages);
    } catch {
      renderEmpty('留言暫時載入唔到，稍後再試。');
    }
  };

  const errors = {
    too_fast: '慢少少，20 秒後再留一次。',
    daily_limit: '今日留得太多啦，聽日再嚟。',
    too_many_links: '留言最多只可以有兩條連結。',
    message_too_short: '寫多幾個字先發佈啦。',
    rejected: '發佈失敗，請再試一次。',
  };

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const data = new FormData(form);
    const payload = {
      name: String(data.get('name') || ''),
      message: String(data.get('message') || ''),
      website: String(data.get('website') || ''),
    };

    if (payload.message.trim().length < 2) {
      setStatus('寫多幾個字先發佈啦。', 'warn');
      return;
    }

    submit.disabled = true;
    setStatus('發佈中…');
    try {
      const response = await fetch('/api/guestbook', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const result = await response.json();
      if (!response.ok || !result.ok) {
        setStatus(errors[result.error] || '發佈失敗，請再試一次。', 'warn');
        return;
      }

      const empty = list.querySelector('.gb-empty');
      if (empty) list.replaceChildren();
      list.prepend(renderItem(result.message));
      form.reset();
      setStatus('已發佈 ✓', 'ok');
    } catch {
      setStatus('網絡問題，發佈唔到，請再試。', 'warn');
    } finally {
      submit.disabled = false;
    }
  });

  load();
})();
