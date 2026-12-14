/**
 * [INPUT]: 读取 4K 摄影链接、弹窗和当前 Pages 地址。
 * [OUTPUT]: 切换封面、打开大图，统一弹窗的轻触、点击与键盘入口。
 * [POS]: 不请求外部接口。离线导航保留原文件链接，Pages 导航指向项目仓库。
 * [PROTOCOL]: Update this header on change, then check AGENTS.md
 */
const exhibit = (() => {
  const viewer = document.querySelector('#viewer');
  const print = document.querySelector('#print');
  const original = document.querySelector('#original');
  const cover = document.querySelector('.cover');
  const hero = document.querySelector('#hero-photo');
  const anchors = [...document.querySelectorAll('[data-shot]')];
  const photos = anchors.map(anchor => ({
    ...anchor.dataset, href: anchor.href, alt: anchor.querySelector('img').alt
  }));
  let coverIndex = 0;
  let photoIndex = 0;

  function show(mode, title, specs, url) {
    viewer.dataset.mode = mode;
    for (const item of document.querySelectorAll('.stage > *')) item.hidden = item.id !== mode;
    document.querySelector('#photos').hidden = mode !== 'print';
    document.querySelector('#look').hidden = mode !== 'panorama';
    document.querySelector('#object-title').textContent = title;
    document.querySelector('#specs').textContent = specs;
    original.href = url;
    if (!viewer.open) viewer.showModal();
  }

  function changeCover(index) {
    coverIndex = (index + photos.length) % photos.length;
    const photo = photos[coverIndex];
    hero.src = photo.href;
    hero.alt = photo.alt;
    cover.href = photo.href;
    cover.setAttribute('aria-label', `放大封面，${photo.title}`);
    document.querySelector('#ordinal').textContent = String(coverIndex + 1).padStart(2, '0');
  }

  function changePhoto(index) {
    photoIndex = (index + photos.length) % photos.length;
    const photo = photos[photoIndex];
    print.alt = photo.alt;
    print.src = photo.href;
    show('print', `${photo.shot}　${photo.title}`, photo.meta, photo.href);
  }

  function browse(step) {
    if (viewer.open) changePhoto(photoIndex + step);
    else changeCover(coverIndex + step);
  }

  function intercept(anchor, action) {
    anchor.addEventListener('click', event => {
      if (event.ctrlKey || event.shiftKey || event.metaKey || event.altKey || !viewer.showModal) return;
      event.preventDefault();
      action();
    });
  }

  anchors.forEach((anchor, index) => intercept(anchor, () => changePhoto(index || coverIndex)));
  document.querySelector('.enlarge').onclick = () => changePhoto(coverIndex);
  for (const button of document.querySelectorAll('.next, .previous')) {
    button.onclick = () => browse(button.classList.contains('next') ? 1 : -1);
  }
  document.querySelector('.close').onclick = () => viewer.close();
  let tap;
  viewer.addEventListener('touchstart', event => {
    const button = event.target.closest('button');
    tap = button && event.touches.length === 1 ? {button, start: event.touches[0]} : null;
  }, {passive: true});
  viewer.addEventListener('touchend', event => {
    if (!tap) return;
    const {button, start} = tap;
    tap = null;
    const end = event.changedTouches[0];
    if (!event.cancelable || Math.hypot(start.clientX - end.clientX, start.clientY - end.clientY) > 10) return;
    event.preventDefault();
    button.click();
  }, {passive: false});
  viewer.addEventListener('close', () => {
    print.removeAttribute('src');
  });
  document.addEventListener('keydown', event => {
    if (event.altKey || event.metaKey || event.ctrlKey) return;
    if (viewer.open ? viewer.dataset.mode !== 'print' : document.querySelector('.hero').getBoundingClientRect().bottom < 80) return;
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      event.preventDefault();
      browse(event.key === 'ArrowRight' ? 1 : -1);
    }
  });
  let start;
  print.onpointerdown = event => { start = [event.clientX, event.clientY]; };
  print.onpointercancel = () => { start = null; };
  print.onpointerup = event => {
    if (!start) return;
    const dx = event.clientX - start[0];
    if (Math.abs(dx) > 55 && Math.abs(event.clientY - start[1]) < Math.abs(dx)) browse(dx < 0 ? 1 : -1);
    start = null;
  };

  const owner = location.hostname.match(/^([\w-]+)\.github\.io$/i)?.[1];
  const repository = location.pathname.split('/')[1];
  const source = document.querySelector('[data-repo]');
  source.setAttribute('aria-label', '建模源码');
  if (owner && /^[\w.-]+$/.test(repository) && repository !== 'index.html') {
    source.href = `https://github.com/${owner}/${repository}`;
    source.querySelector('span').textContent = 'GitHub';
    source.setAttribute('aria-label', 'GitHub 建模源码');
    for (const anchor of document.querySelectorAll('[data-file]')) {
      anchor.href = `${source.href}/blob/HEAD/${anchor.dataset.file}`;
    }
  } else {
    const details = document.querySelector('#source');
    if (location.protocol !== 'file:') {
      const links = details.querySelector('.links');
      links.replaceChildren();
      for (const [name, href] of [['制作手记', 'process.md'], ['版权与使用条款', 'rights.html']]) {
        const anchor = document.createElement('a');
        anchor.href = href;
        anchor.textContent = `${name} ↗`;
        links.append(anchor);
      }
      source.querySelector('span').textContent = '制作说明';
      source.setAttribute('aria-label', '制作说明');
    }
    source.addEventListener('click', () => { details.open = true; });
    if (location.hash === '#source') details.open = true;
  }
  return { show, intercept };
})();
