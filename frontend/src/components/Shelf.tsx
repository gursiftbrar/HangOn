import { useEffect, useRef, useState } from "react";
import { Plus, Ellipsis, FolderOpen, Pin, FileText, Image as ImageIcon, X } from "lucide-react";
import { connectBridge, type ShelfItem, type HangOnBridge } from "../bridge";
import "./Shelf.css";

function formatSize(bytes: number) {
  if (bytes >= 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

function FileCard({
  item,
  bridge,
  selected,
  onSelect
}: {
  item: ShelfItem;
  bridge?: HangOnBridge;
  selected: boolean;
  onSelect: () => void;
}) {
  const [thumbnail, setThumbnail] = useState("");
  const dragOrigin = useRef<{ x: number; y: number } | null>(null);
  const dragStarted = useRef(false);
  const isImage = item.type === "screenshot" || /\.(png|jpe?g|webp|heic|tiff|bmp)$/i.test(item.extension);
  useEffect(() => {
    let active = true;
    setThumbnail("");
    if (isImage && bridge?.getThumbnail) {
      bridge.getThumbnail(item.id, data => { if (active) setThumbnail(data); });
    }
    return () => { active = false; };
  }, [bridge, item.id, isImage]);
  return (
  <article
    className={`file-card ${selected ? "selected" : ""}`}
    title={item.name}

    onPointerDown={event => {
      if (event.button !== 0) return;

      if (
        event.target instanceof Element &&
        event.target.closest("button")
      ) return;

      dragStarted.current = false;

      dragOrigin.current = {
        x: event.clientX,
        y: event.clientY
      };

      event.currentTarget.setPointerCapture(event.pointerId);
    }}

    onPointerMove={event => {
      if (!dragOrigin.current || dragStarted.current) return;
      if (!(event.buttons & 1) || !bridge) return;

      const distance = Math.hypot(
        event.clientX - dragOrigin.current.x,
        event.clientY - dragOrigin.current.y
      );

      if (distance >= 6) {
        dragStarted.current = true;
        dragOrigin.current = null;

        if (event.currentTarget.hasPointerCapture(event.pointerId)) {
          event.currentTarget.releasePointerCapture(event.pointerId);
        }

        bridge.startFileDrag(item.id);
      }
    }}

    onPointerUp={() => {
      dragOrigin.current = null;
    }}

    onPointerCancel={() => {
      dragOrigin.current = null;
    }}

    onDragStart={event => event.preventDefault()}

    onClick={() => {
      if (dragStarted.current) {
        dragStarted.current = false;
        return;
      }

      onSelect();
    }}
>
      <div className="file-preview">
        {thumbnail ? <img src={thumbnail} alt="" draggable={false} /> : item.extension.toLowerCase() === ".pdf" ? (
          <div className="pdf-icon"><FileText size={31} strokeWidth={1.4} /><span>PDF</span></div>
        ) : isImage ? <ImageIcon size={28} strokeWidth={1.4} /> : <FileText size={28} strokeWidth={1.4} />}
      </div>
      <span className="file-name">{item.name}</span>
      <span className="file-size">{formatSize(item.size)}</span>
      {item.pinned && !selected && (
        <span className="pinned-indicator" title="Pinned">
          <Pin size={10} fill="currentColor" />
        </span>
      )}
      
      {selected && (
        <>
          <button
            className={`file-action pin-file ${item.pinned ? "pinned" : ""}`}
            aria-label={item.pinned ? "Unpin" : "Pin"}
            title={item.pinned ? "Unpin" : "Pin"}
            onClick={event => {
              event.stopPropagation();
              bridge?.togglePin(item.id);
            }}
          >
            <Pin
              size={11}
              fill={item.pinned ? "currentColor" : "none"}
            />
          </button>

          <button
            className="file-action remove-file"
            aria-label={`Remove ${item.name}`}
            title="Remove from Shelf"
            onClick={event => {
              event.stopPropagation();
              bridge?.removeItem(item.id);
            }}
          >
            <X size={12} />
          </button>
        </>
      )}
    </article>
  );
}

export default function Shelf() {
  const [bridge, setBridge] = useState<HangOnBridge>();
  const [files, setFiles] = useState<ShelfItem[]>([]);
  const [selectedItemId, setSelectedItemId] = useState<string | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const [pinnedOnly, setPinnedOnly] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState("");
  const root = useRef<HTMLDivElement>(null);
  const menu = useRef<HTMLDivElement>(null);
  useEffect(() => connectBridge(setBridge), []);
  useEffect(() => {
    if (!bridge) return;
    let active = true;
    const update = (json: string) => { if (active) { try { setFiles(JSON.parse(json)); } catch { setError("Could not read Shelf items"); } } };
    const onError = (message: string) => { if (active) setError(message); };
    bridge.shelfChanged.connect(update);
    bridge.errorOccurred.connect(onError);
    bridge.getItems(update);
    return () => { active = false; bridge.shelfChanged.disconnect(update); bridge.errorOccurred.disconnect(onError); };
  }, [bridge]);
  useEffect(() => {
    const start = () => { setDragging(true); setMenuOpen(false); };
    const end = () => setDragging(false);
    const reveal = () => {
      setMenuOpen(false);
      setDragging(false);
      setSelectedItemId(null);
      root.current?.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 120, easing: "ease-out" });
    };
    const outside = (event: PointerEvent) => {
    if (!menu.current?.contains(event.target as Node)) {
      setMenuOpen(false);
    }

    if (!(event.target instanceof Element) ||
          !event.target.closest(".file-card")) {
        setSelectedItemId(null);
      }
    };
      const escape = (event: KeyboardEvent) => {
        if (event.key === "Escape") {
          setMenuOpen(false);
          setSelectedItemId(null);
        }
      };
    window.addEventListener("hangon-drag-start", start);
    window.addEventListener("hangon-drag-end", end);
    window.addEventListener("hangon-shelf-reveal", reveal);
    document.addEventListener("pointerdown", outside);
    document.addEventListener("keydown", escape);
    return () => {
      window.removeEventListener("hangon-drag-start", start);
      window.removeEventListener("hangon-drag-end", end);
      window.removeEventListener("hangon-shelf-reveal", reveal);
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("keydown", escape);
    };
  }, []);
  const visible = pinnedOnly ? files.filter(f => f.pinned) : files;
  return (
    <div
      className="shelf"
      ref={root}
      onContextMenu={event => event.preventDefault()}
    >
      {/* The native window paints the background; React only draws the content. */}
      <div className="notch-item-count">{files.length} {files.length === 1 ? "item" : "items"}</div>
      <header className="shelf-header">
        <h2>Shelf {pinnedOnly && <span className="filter-label">Pinned</span>}</h2>
        <div className="menu-anchor" ref={menu}>
          <button className="manage-button" aria-label="Manage Shelf" aria-expanded={menuOpen} onClick={() => setMenuOpen(v => !v)}><Ellipsis size={16} strokeWidth={2} /></button>
          {menuOpen && <div className="shelf-menu">
            <button disabled={!bridge} onClick={() => { bridge?.openShelfFolder(); setMenuOpen(false); }}><FolderOpen size={15} /> Open Shelf Folder</button>
            <button onClick={() => { setPinnedOnly(v => !v); setMenuOpen(false); }}><Pin size={15} /> {pinnedOnly ? "Show All Items" : "Pinned Items"}</button>
          </div>}
        </div>
      </header>
      <div className={`drop-zone ${dragging ? "dragging" : ""}`} onDragOver={event => event.preventDefault()} onDrop={event => event.preventDefault()}>
        {dragging || visible.length === 0 ? <div className="empty-state">
          <div className="plus-icon"><Plus size={18} strokeWidth={1.5} /></div>
          <strong>{dragging ? "Release to add to Shelf" : pinnedOnly ? "No pinned items" : "Drop files here"}</strong>
          <span>{!bridge ? "Connect to HangOn to access files" : "Screenshots appear automatically"}</span>
        </div> : <div className="file-list">
          {visible.map(item => (
            <FileCard
              key={item.id}
              item={item}
              bridge={bridge}
              selected={selectedItemId === item.id}
              onSelect={() =>
                setSelectedItemId(current =>
                  current === item.id ? null : item.id
                )
              }
            />
          ))}
          <div className="drop-more"><div className="plus-icon"><Plus size={16} strokeWidth={1.5} /></div><span>Drop more files</span></div>
        </div>}
      </div>
      {error && <button className="error-message" title={error} onClick={() => setError("")}>{error} <X size={11} /></button>}
    </div>
  );
}
