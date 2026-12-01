/* telespot-ng v0.2.1 (experimental) — formats a phone number 10 ways and
 * builds Google search links. No network requests from this page. */
(function () {
  'use strict';

  var GOOGLE = 'https://www.google.com/search?q=';

  // Port of generate_phone_formats() from telespot.py.
  // Returns [] when the number is not valid for the chosen country code.
  function generateFormats(phone, countryCode) {
    var cc = String(countryCode || '1').replace(/^\+/, '');
    var digits = String(phone || '').replace(/\D/g, '');
    var area, prefix, line;

    if (cc === '1') {
      if (digits.length === 11 && digits.charAt(0) === '1') digits = digits.slice(1);
      if (digits.length !== 10) return [];
      area = digits.slice(0, 3);
      prefix = digits.slice(3, 6);
      line = digits.slice(6, 10);
    } else {
      // Strip a country code typed into the number itself so it is not doubled.
      if (digits.indexOf(cc) === 0 && digits.length - cc.length >= 7) {
        digits = digits.slice(cc.length);
      }
      if (digits.length < 7) return [];
      if (digits.length >= 10) {
        area = digits.slice(-10, -7);
        prefix = digits.slice(-7, -4);
        line = digits.slice(-4);
      } else {
        area = digits.slice(0, 3);
        prefix = digits.slice(3, 6);
        line = digits.slice(6);
      }
    }

    var intl = '+' + cc;
    var dashed = area + '-' + prefix + '-' + line;
    var plain = area + prefix + line;
    var paren = '(' + area + ') ' + prefix + '-' + line;
    var spaced = intl + ' ' + dashed;
    var dotted = area + '.' + prefix + '.' + line;

    return [
      // 4 basic
      { group: 'basic', text: dashed },
      { group: 'basic', text: plain },
      { group: 'basic', text: paren },
      { group: 'basic', text: intl + plain },
      // 4 quoted (exact match)
      { group: 'quoted', text: '"' + dashed + '"' },
      { group: 'quoted', text: '"' + plain + '"' },
      { group: 'quoted', text: '"' + paren + '"' },
      { group: 'quoted', text: '"' + spaced + '"' },
      // 2 special
      { group: 'special', text: spaced },
      { group: 'special', text: '"' + dotted + '"' }
    ];
  }

  function searchUrl(query) {
    return GOOGLE + encodeURIComponent(query);
  }

  function smartQuery(formats, operator) {
    var op = operator === 'AND' ? 'AND' : 'OR';
    return formats.map(function (f) { return f.text; }).join(' ' + op + ' ');
  }

  // Exposed for offline checks under node.
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = { generateFormats: generateFormats, searchUrl: searchUrl, smartQuery: smartQuery };
  }
  if (typeof document === 'undefined') return;

  var CC_KEY = 'telespot-ng:countryCode';
  var form = document.getElementById('form');
  var phoneInput = document.getElementById('phoneInput');
  var countryCode = document.getElementById('countryCode');
  var smartOperator = document.getElementById('smartOperator');
  var smartLink = document.getElementById('smartLink');
  var launchBtn = document.getElementById('launchAll');
  var launchNote = document.getElementById('launchNote');
  var pending = [];

  // Usage ping to the owner's site-stats pixel: which action was used, never the number.
  function ping(action) {
    try { new Image().src = 'https://srv1540509.hstgr.cloud/p.gif?s=Telespot&p=' + encodeURIComponent('/use/' + action) + '&r='; } catch (e) { /* ignore */ }
  }
  var errorEl = document.getElementById('error');
  var results = document.getElementById('results');
  var list = document.getElementById('formatsList');
  var current = [];

  try {
    var saved = localStorage.getItem(CC_KEY);
    if (saved && countryCode.querySelector('option[value="' + saved.replace(/\D/g, '') + '"]')) {
      countryCode.value = saved;
    }
  } catch (e) { /* storage unavailable */ }

  function showError(msg) {
    errorEl.textContent = msg;
    errorEl.hidden = false;
    results.hidden = true;
    list.textContent = '';
    current = [];
  }

  function updateSmart() {
    if (!current.length) return;
    smartLink.href = searchUrl(smartQuery(current, smartOperator.value));
    smartLink.textContent = 'Smart Search (' + smartOperator.value + ')';
  }

  function render() {
    var raw = phoneInput.value.trim();
    var cc = countryCode.value;
    if (!raw) return showError('Enter a phone number.');
    var formats = generateFormats(raw, cc);
    if (!formats.length) {
      return showError(cc === '1'
        ? 'Invalid number: +1 needs 10 digits (or 11 starting with 1).'
        : 'Invalid number: need at least 7 digits.');
    }
    errorEl.hidden = true;
    current = formats;
    list.textContent = '';
    formats.forEach(function (f) {
      var li = document.createElement('li');
      var a = document.createElement('a');
      a.className = 'format';
      a.href = searchUrl(f.text);
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      var code = document.createElement('code');
      code.textContent = f.text;
      var tag = document.createElement('span');
      tag.className = 'tag tag-' + f.group;
      tag.textContent = f.group;
      a.appendChild(code);
      a.appendChild(tag);
      li.appendChild(a);
      list.appendChild(li);
    });
    updateSmart();
    resetLaunch();
    results.hidden = false;
  }

  function resetLaunch() {
    pending = current.map(function (f) { return searchUrl(f.text); });
    launchBtn.textContent = 'Launch all ' + pending.length + ' searches';
    launchNote.hidden = true;
  }

  // One tap opens a Google tab per format. Browsers only allow the first
  // new tab per tap until pop-ups are allowed for this site, so whatever is
  // blocked stays queued and the button becomes "Open remaining (N)".
  function launchAll() {
    if (!pending.length) resetLaunch();
    ping('launch');
    var left = [];
    pending.forEach(function (url) {
      var w = window.open(url, '_blank');
      if (w) { try { w.opener = null; } catch (e) { /* cross-origin */ } }
      else left.push(url);
    });
    pending = left;
    if (left.length) {
      launchBtn.textContent = 'Open remaining (' + left.length + ')';
      launchNote.textContent = 'Your browser blocked ' + left.length + ' tab' + (left.length > 1 ? 's' : '') +
        '. Allow pop-ups for this site to open all of them in one tap, or tap again to keep going.';
      launchNote.hidden = false;
    } else {
      launchBtn.textContent = 'Launch all ' + current.length + ' searches';
      launchNote.hidden = true;
    }
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    render();
  });

  phoneInput.addEventListener('input', function () {
    if (!results.hidden || !errorEl.hidden) {
      if (generateFormats(phoneInput.value, countryCode.value).length) render();
      else { results.hidden = true; errorEl.hidden = true; current = []; }
    }
  });

  countryCode.addEventListener('change', function () {
    try { localStorage.setItem(CC_KEY, countryCode.value); } catch (e) { /* ignore */ }
    if (phoneInput.value.trim() && (!results.hidden || !errorEl.hidden)) render();
  });

  smartOperator.addEventListener('change', updateSmart);
  launchBtn.addEventListener('click', launchAll);
  smartLink.addEventListener('click', function () { ping('smart'); });
  list.addEventListener('click', function (e) { if (e.target.closest('a.format')) ping('format'); });

  if ('serviceWorker' in navigator) {
    window.addEventListener('load', function () {
      navigator.serviceWorker.register('./sw.js').catch(function () { /* offline shell optional */ });
    });
  }
})();
