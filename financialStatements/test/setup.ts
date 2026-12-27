// jsdom は寸法を常に 0 と返し、recharts は幅 0 だと何も描画しないため、固定の寸法を返す。
const WIDTH = 800;
const HEIGHT = 350;

const rect = new DOMRect(0, 0, WIDTH, HEIGHT);

globalThis.ResizeObserver = class ResizeObserver {
  #callback: ResizeObserverCallback;

  constructor(callback: ResizeObserverCallback) {
    this.#callback = callback;
  }

  observe(target: Element) {
    this.#callback([{ target, contentRect: rect, borderBoxSize: [], contentBoxSize: [], devicePixelContentBoxSize: [] }], this);
  }

  unobserve() {}

  disconnect() {}
};

for (const [prop, value] of Object.entries({
  offsetWidth: WIDTH,
  offsetHeight: HEIGHT,
  clientWidth: WIDTH,
  clientHeight: HEIGHT,
})) {
  Object.defineProperty(HTMLElement.prototype, prop, { configurable: true, value });
}

HTMLElement.prototype.getBoundingClientRect = () => rect;
