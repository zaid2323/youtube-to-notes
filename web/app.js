const get = id => document.getElementById(id);
const input = get('url');
const status = get('status');
const player = get('player');
const preview = get('preview');
const raw = get('raw');
const buttons = [get('copy'), get('download')];
let markdown = '';
let playing = '';

function announce(message, failed = false) {
  status.textContent = message;
  status.toggleAttribute('data-error', failed);
}

function showVideo(id) {
  if (id === playing) return;
  const frame = document.createElement('iframe');
  frame.title = 'Lecteur vidéo YouTube';
  frame.src = 'https://www.youtube-nocookie.com/embed/' + id;
  frame.referrerPolicy = 'strict-origin-when-cross-origin';
  frame.allowFullscreen = true;
  player.replaceChildren(frame);
  playing = id;
}

function videoId(value) {
  try {
    const url = new URL(value);
    if (!['https:', 'http:'].includes(url.protocol) || url.username || url.password || url.port) return '';
    let id;
    if (url.hostname === 'youtu.be') id = url.pathname.slice(1);
    if (['youtube.com', 'www.youtube.com', 'm.youtube.com', 'music.youtube.com', 'www.youtube-nocookie.com'].includes(url.hostname)) {
      id = url.pathname === '/watch' ? url.searchParams.get('v') : url.pathname.match(/^\/(?:shorts|embed|live)\/([^/]+)$/)?.[1];
    }
    return /^[A-Za-z0-9_-]{11}$/.test(id || '') ? id : '';
  } catch {
    return '';
  }
}

function render(text) {
  preview.replaceChildren();
  let list = null;
  for (const line of text.split(/\r?\n/)) {
    const heading = line.match(/^(#{1,6})\s+(.+)/);
    const bullet = line.match(/^\s*(?:[-*+]\s+|\d+\.\s+)(.+)/);
    if (!bullet) list = null;
    if (!line.trim()) continue;
    if (bullet && !list) {
      list = document.createElement(/^\s*\d/.test(line) ? 'ol' : 'ul');
      preview.append(list);
    }
    const element = document.createElement(heading ? 'h' + Math.min(6, heading[1].length + 1) : bullet ? 'li' : 'p');
    const value = heading?.[2] ?? bullet?.[1] ?? line;
    for (const part of value.split(/(\*\*[^*]+\*\*|`[^`]+`)/)) {
      if (part.startsWith('**') && part.endsWith('**')) {
        const strong = document.createElement('strong');
        strong.textContent = part.slice(2, -2);
        element.append(strong);
      } else if (part.startsWith('`') && part.endsWith('`') && part.length > 2) {
        const code = document.createElement('code');
        code.textContent = part.slice(1, -1);
        element.append(code);
      } else {
        element.append(part);
      }
    }
    (list || preview).append(element);
  }
  raw.textContent = text;
}

const tabs = [get('preview-tab'), get('raw-tab')];
for (const tab of tabs) {
  tab.addEventListener('click', () => {
    for (const option of tabs) {
      const selected = option === tab;
      option.setAttribute('aria-selected', selected);
      option.tabIndex = selected ? 0 : -1;
      get(option.getAttribute('aria-controls')).hidden = !selected;
    }
  });
  tab.addEventListener('keydown', event => {
    if (!['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
    event.preventDefault();
    const next = tabs.find(option => option !== tab);
    next.click();
    next.focus();
  });
}

get('note-form').addEventListener('submit', async event => {
  event.preventDefault();
  const id = videoId(input.value.trim());
  if (!id) {
    announce('Colle un lien valide vers une vidéo YouTube.', true);
    return;
  }
  const generate = get('generate');
  if (generate.disabled) return;
  generate.disabled = true;
  for (const button of buttons) button.disabled = true;
  markdown = '';
  raw.textContent = '';
  preview.textContent = 'La fiche est en cours de génération.';
  showVideo(id);
  announce('Récupération des sous-titres et génération des notes…');
  try {
    const response = await fetch('/api/notes', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({youtube_url: input.value.trim()}),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'La génération a échoué.');
    markdown = result.markdown;
    render(markdown);
    for (const button of buttons) button.disabled = false;
    announce('Fiche prête à relire.');
  } catch (error) {
    preview.textContent = 'Aucune fiche à afficher.';
    announce(error.message, true);
  } finally {
    generate.disabled = false;
  }
});

get('copy').addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(markdown);
    announce('Markdown copié.');
  } catch {
    announce('La copie a échoué. Sélectionne le texte dans l’onglet Markdown.', true);
  }
});

get('download').addEventListener('click', () => {
  const url = URL.createObjectURL(new Blob([markdown], {type: 'text/markdown;charset=utf-8'}));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'study_notes.md';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
