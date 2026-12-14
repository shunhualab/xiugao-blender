/**
 * [INPUT]: 读取 4K 封面、8K 全景生成的六面图集、exhibit 弹窗和指针方向。
 * [OUTPUT]: 按图集实际边长设置透视立方体。支持拖动、缩放、重置和键盘操作。
 * [POS]: 打开时先呈现同机位封面。关闭时解除图集引用。离线使用 CSS 透视。
 * [PROTOCOL]: Update this header on change, then check AGENTS.md
 */
(() => {
  const view = document.querySelector('#panorama');
  const cube = document.querySelector('#cube');
  const viewer = document.querySelector('#viewer');
  const specs = document.querySelector('#specs');
  const faces = ['rotateY(0deg)', 'rotateY(-90deg)', 'rotateY(180deg)',
    'rotateY(90deg)', 'rotateX(-90deg)', 'rotateX(90deg)'];
  let yaw, pitch, zoom, initial, pointer, active;
  for (const [index, rotation] of faces.entries()) {
    const face = document.createElement('div');
    face.style.transform = `${rotation} translateZ(calc(.5px - var(--side) / 2))`;
    face.style.backgroundPosition = `${index % 3 * 50}% ${Math.floor(index / 3) * 100}%`;
    cube.append(face);
  }

  function paint() {
    if (view.hidden) return;
    const focal = Math.max(view.clientWidth * .45, view.clientHeight * .63) * zoom;
    view.style.perspective = `${focal}px`;
    cube.style.transform = `translateZ(${focal}px) rotateX(${pitch}deg) rotateY(${yaw}deg)`;
  }
  function move(horizontal, vertical, scale = 1) {
    yaw = (yaw + horizontal) % 360;
    pitch = Math.max(-89, Math.min(89, pitch + vertical));
    zoom = Math.max(.72, Math.min(2.8, zoom * scale));
    paint();
  }
  function reset() {
    yaw = 0;
    pitch = initial;
    zoom = 1;
    paint();
  }
  async function openRoom(link) {
    const room = link.dataset.pano;
    initial = room === 'court' ? 9 : 5;
    const image = new Image();
    active = image;
    cube.hidden = true;
    view.style.backgroundImage = `url("${link.querySelector('img').src}")`;
    exhibit.show('panorama', link.dataset.title, '正在载入 8K 全景…', link.href);
    reset();
    view.focus({preventScroll: true});
    image.src = `gallery/${room}-cube.webp`;
    try {
      await image.decode();
    } catch {
      if (image === active) specs.textContent = '加载失败，可打开原图';
      return;
    }
    if (image !== active || !viewer.open || view.hidden) return;
    cube.style.setProperty('--side', `${image.naturalWidth / 3}px`);
    cube.style.setProperty('--atlas', `url("${image.src}")`);
    cube.hidden = false;
    view.style.backgroundImage = '';
    specs.textContent = '8K　·　拖动环视';
  }
  for (const link of document.querySelectorAll('[data-pano]')) {
    exhibit.intercept(link, () => openRoom(link));
  }
  viewer.addEventListener('close', () => {
    if (viewer.open || !active) return;
    active = null;
    pointer = null;
    cube.hidden = true;
    cube.style.removeProperty('--atlas');
    view.style.backgroundImage = '';
  });
  new ResizeObserver(paint).observe(view);
  document.querySelector('#less').onclick = () => move(0, 0, .83);
  document.querySelector('#more').onclick = () => move(0, 0, 1.2);
  document.querySelector('#reset').onclick = reset;
  view.onpointerdown = event => {
    view.setPointerCapture(event.pointerId);
    pointer = event;
  };
  view.onpointermove = event => {
    if (pointer?.pointerId !== event.pointerId) return;
    const scale = 95 / (Math.max(view.clientWidth, view.clientHeight) * zoom);
    move((pointer.clientX - event.clientX) * scale, (event.clientY - pointer.clientY) * scale);
    pointer = event;
  };
  view.onlostpointercapture = () => { pointer = null; };
  view.addEventListener('wheel', event => {
    event.preventDefault();
    move(0, 0, Math.exp(-event.deltaY * .001));
  }, {passive: false});
  view.onkeydown = event => {
    const keys = {ArrowLeft: [-8,0], ArrowRight: [8,0], ArrowUp: [0,7], ArrowDown: [0,-7],
      '+': [0,0,1.2], '=': [0,0,1.2], '-': [0,0,.83]};
    if (event.key === 'Home') reset();
    else if (Object.hasOwn(keys, event.key)) move(...keys[event.key]);
    else return;
    event.preventDefault();
  };
})();
