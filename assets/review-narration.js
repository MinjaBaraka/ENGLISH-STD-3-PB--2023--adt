/* Keep text resources authoritative and recordings consistent with the review.
 * The generated audio-status resource is embedded in the offline preloader.
 * No compiled reader code is modified.
 */
(() => {
  'use strict';
  const resourceFetch = window.fetch.bind(window);
  const statusPromise = resourceFetch('./content/i18n/en-GB/audio-status.json')
    .then(response => {
      if (!response.ok) throw new Error('Narration status could not be loaded');
      return response.json();
    });
  window.fetch = async (input, init) => {
    const url = typeof input === 'string' ? input : input?.url || '';
    const response = await resourceFetch(input, init);
    if (!/(?:^|\/)content\/i18n\/en-GB\/audios\.json(?:\?|$)/.test(url)) return response;
    const status = await statusPromise;
    const audios = await response.clone().json();
    // A stale recording must never narrate revised text. Ready recordings have
    // content-versioned filenames, and are installed by the production tool.
    for (const id of status.pendingTextIds || []) delete audios[id];
    return new Response(JSON.stringify(audios), {
      status: response.status,
      headers: { 'Content-Type': 'application/json' }
    });
  };
})();
