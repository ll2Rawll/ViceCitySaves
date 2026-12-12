(() => {
  'use strict';
  if (window.parent === window || !window.parent.VCSPhone) {
    location.replace('../');
    return;
  }
  const host = window.parent.VCSPhone;
  window.VCSMobile = true;
  document.documentElement.classList.add('on-phone');
  const normalFetch = window.fetch.bind(window);
  window.fetch = async (input, opts = {}) => {
    const url = new URL(input instanceof Request ? input.url : input, location.href);
    if (url.origin === location.origin && url.pathname.startsWith('/api/')) {
      const { status, headers, type, body } = await host.api(url.pathname + url.search, opts);
      return new Response(body, { status, headers: { 'Content-Type': type, ...headers } });
    }
    if (url.origin === location.origin && url.pathname.startsWith('/mapart/')) {
      const path = new URL('mapart/' + url.pathname.slice(8) + url.search, location.href);
      return normalFetch(path, opts);
    }
    return normalFetch(input, opts);
  };
  const click = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function () {
    if (this.hasAttribute('download') && this.pathname.startsWith('/api/')) {
      fetch(this.href)
        .then((r) => r.blob())
        .then((b) => host.download(b, this.download));
      return;
    }
    return click.call(this);
  };
  document.addEventListener(
    'click',
    (e) => {
      const link = e.target.closest?.('a[download]');
      if (link?.pathname.startsWith('/api/')) {
        e.preventDefault();
        link.click();
      }
    },
    true,
  );
})();
