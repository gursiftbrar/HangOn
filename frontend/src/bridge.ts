export interface ShelfItem {
  id: string;
  name: string;
  path: string;
  original_path: string;
  type: "file" | "screenshot";
  extension: string;
  size: number;
  pinned: boolean;
  used: boolean;
  created_at: string;
}
interface QtSignal<T> {
  connect: (callback: (value: T) => void) => void;
  disconnect: (callback: (value: T) => void) => void;
}
export interface HangOnBridge {
  getItems: (callback: (json: string) => void) => void;
  getThumbnail: (id: string, callback: (data: string) => void) => void;
  removeItem: (id: string) => void;
  togglePin: (id: string) => void;
  openShelfFolder: () => void;
  startFileDrag(id: string): void;
  shelfChanged: QtSignal<string>;
  itemReceived: QtSignal<string>;
  errorOccurred: QtSignal<string>;
}
declare global {
  interface Window { hangonBridge?: HangOnBridge }
}
export function connectBridge(callback: (bridge: HangOnBridge) => void) {
  function ready() { if (window.hangonBridge) callback(window.hangonBridge); }
  window.addEventListener("hangon-ready", ready);
  ready();
  return () => window.removeEventListener("hangon-ready", ready);
}
