/* Seed the reader's supported preference before its compiled runtime starts. */
(() => {
  'use strict';
  const key = 'describeImagesMode';
  let saved = null;
  try { saved = localStorage.getItem(key); } catch (_) {}
  const cookie = document.cookie.match(/(?:^|;\s*)describeImagesMode=([^;]*)/);
  // A reader can still explicitly turn descriptions off in Settings.
  if (saved !== null || cookie) return;
  try { localStorage.setItem(key, 'true'); } catch (_) {}
  const directory = location.pathname.replace(/[^/]*$/, '') || '/';
  document.cookie = `${key}=true; Max-Age=31536000; Path=${directory}; SameSite=Lax`;
})();
