import { useEffect, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { Canvas, Rect, Textbox } from 'fabric';
import { api } from '../../api/client';

// The on-screen canvas is drawn smaller than a real A4 page for comfortable
// editing; SCALE converts canvas pixels back to PDF points (A4 = 595x842pt)
// when saving, and the inverse when loading an existing layout.
const CANVAS_WIDTH = 420;
const CANVAS_HEIGHT = 594;
const SCALE = 595 / CANVAS_WIDTH;

function makeTextbox(label, left, top, fontSize = 14) {
  return new Textbox(label, {
    left,
    top,
    width: 160,
    fontSize,
    fontFamily: 'Helvetica',
    editable: false,
    borderColor: '#2451c9',
    cornerColor: '#2451c9',
    cornerSize: 8,
    transparentCorners: false,
  });
}

function makePlaceholderBox(label, left, top, width, height, fill) {
  const rect = new Rect({
    left,
    top,
    width,
    height,
    fill,
    stroke: '#9aa3b2',
    strokeDashArray: [4, 3],
  });
  return rect;
}

export default function TemplateDesigner() {
  const { templateId } = useParams();
  const navigate = useNavigate();
  const canvasElRef = useRef(null);
  const fabricCanvasRef = useRef(null);
  const elementsRef = useRef([]); // [{ id, type, dataField, staticText, fabricObject }]
  const nextIdRef = useRef(1);

  const [template, setTemplate] = useState(null);
  const [loadError, setLoadError] = useState('');
  const [selectedId, setSelectedId] = useState(null);
  const [, forceRender] = useState(0);
  const [saveStatus, setSaveStatus] = useState('');

  const selected = elementsRef.current.find((el) => el.id === selectedId);

  useEffect(() => {
    const canvas = new Canvas(canvasElRef.current, {
      width: CANVAS_WIDTH,
      height: CANVAS_HEIGHT,
      backgroundColor: '#ffffff',
    });
    fabricCanvasRef.current = canvas;

    const syncSelection = () => {
      const active = canvas.getActiveObject();
      const match = elementsRef.current.find((el) => el.fabricObject === active);
      setSelectedId(match ? match.id : null);
    };
    canvas.on('selection:created', syncSelection);
    canvas.on('selection:updated', syncSelection);
    canvas.on('selection:cleared', () => setSelectedId(null));

    const handleKeyDown = (e) => {
      if (e.key === 'Delete' || e.key === 'Backspace') {
        const active = canvas.getActiveObject();
        if (active && document.activeElement === document.body) {
          removeElementByFabricObject(active);
        }
      }
    };
    window.addEventListener('keydown', handleKeyDown);

    // Guards against two races that both land in the same bug (duplicated
    // elements): React StrictMode's dev-mode double-invoke of effects, and
    // navigating from one template straight to another (same component
    // instance, effect re-runs on the new templateId) while the previous
    // fetch is still in flight.
    let cancelled = false;
    api
      .get(`/templates/${templateId}`)
      .then((t) => {
        if (cancelled) return;
        setTemplate(t);
        const elements = t.layout?.elements || [];
        elements.forEach((el) => loadElementOntoCanvas(el));
        canvas.renderAll();
      })
      .catch((err) => {
        if (cancelled) return;
        setLoadError(err.detail || 'Could not load this template.');
      });

    return () => {
      cancelled = true;
      window.removeEventListener('keydown', handleKeyDown);
      canvas.dispose();
      elementsRef.current = [];
      setSelectedId(null);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [templateId]);

  function registerElement(entry) {
    elementsRef.current = [...elementsRef.current, entry];
    forceRender((n) => n + 1);
  }

  function removeElementByFabricObject(fabricObject) {
    const canvas = fabricCanvasRef.current;
    canvas.remove(fabricObject);
    elementsRef.current = elementsRef.current.filter((el) => el.fabricObject !== fabricObject);
    setSelectedId(null);
    forceRender((n) => n + 1);
  }

  function loadElementOntoCanvas(el) {
    const canvas = fabricCanvasRef.current;
    const left = (el.x || 0) / SCALE;
    const top = (el.y || 0) / SCALE;
    const id = nextIdRef.current++;

    if (el.type === 'text') {
      const label = el.data_field ? `{{${el.data_field}}}` : el.static_text || 'Text';
      const box = makeTextbox(label, left, top, (el.font_size || 14) / SCALE);
      box.width = (el.width || 160) / SCALE;
      canvas.add(box);
      elementsRef.current.push({ id, type: 'text', dataField: el.data_field || '', staticText: el.static_text || '', fabricObject: box });
    } else if (el.type === 'qr_code') {
      const size = (el.width || 100) / SCALE;
      const box = makePlaceholderBox('QR', left, top, size, size, '#eef0f3');
      canvas.add(box);
      elementsRef.current.push({ id, type: 'qr_code', fabricObject: box });
    } else if (el.type === 'short_code') {
      const box = makeTextbox('{{short_code}}', left, top, (el.font_size || 12) / SCALE);
      canvas.add(box);
      elementsRef.current.push({ id, type: 'short_code', fabricObject: box });
    } else {
      const width = (el.width || 100) / SCALE;
      const height = (el.height || 50) / SCALE;
      const box = makePlaceholderBox(el.type, left, top, width, height, '#f5f0e6');
      canvas.add(box);
      elementsRef.current.push({ id, type: el.type, fabricObject: box });
    }
  }

  function addTextField() {
    const box = makeTextbox('{{field_name}}', 40, 40);
    fabricCanvasRef.current.add(box);
    registerElement({ id: nextIdRef.current++, type: 'text', dataField: 'field_name', staticText: '', fabricObject: box });
  }

  function addQrCode() {
    const box = makePlaceholderBox('QR', 40, 400, 90, 90, '#eef0f3');
    fabricCanvasRef.current.add(box);
    registerElement({ id: nextIdRef.current++, type: 'qr_code', fabricObject: box });
  }

  function addShortCode() {
    const box = makeTextbox('{{short_code}}', 40, 500, 12);
    fabricCanvasRef.current.add(box);
    registerElement({ id: nextIdRef.current++, type: 'short_code', fabricObject: box });
  }

  function addImagePlaceholder(kind) {
    const box = makePlaceholderBox(kind, 250, 40, 100, 60, '#f5f0e6');
    fabricCanvasRef.current.add(box);
    registerElement({ id: nextIdRef.current++, type: kind, fabricObject: box });
  }

  function updateSelectedDataField(value) {
    elementsRef.current = elementsRef.current.map((el) =>
      el.id === selectedId ? { ...el, dataField: value } : el
    );
    const entry = elementsRef.current.find((el) => el.id === selectedId);
    entry.fabricObject.set('text', value ? `{{${value}}}` : entry.staticText || 'Text');
    fabricCanvasRef.current.renderAll();
    forceRender((n) => n + 1);
  }

  function updateSelectedStaticText(value) {
    elementsRef.current = elementsRef.current.map((el) =>
      el.id === selectedId ? { ...el, staticText: value, dataField: '' } : el
    );
    const entry = elementsRef.current.find((el) => el.id === selectedId);
    entry.fabricObject.set('text', value || 'Text');
    fabricCanvasRef.current.renderAll();
    forceRender((n) => n + 1);
  }

  function updateSelectedFontSize(value) {
    const entry = elementsRef.current.find((el) => el.id === selectedId);
    entry.fabricObject.set('fontSize', Number(value));
    fabricCanvasRef.current.renderAll();
    forceRender((n) => n + 1);
  }

  async function saveLayout() {
    setSaveStatus('Saving…');
    const elements = elementsRef.current.map((el) => {
      const obj = el.fabricObject;
      const width = obj.width * (obj.scaleX || 1) * SCALE;
      const height = obj.height * (obj.scaleY || 1) * SCALE;
      const base = { type: el.type, x: obj.left * SCALE, y: obj.top * SCALE, width, height };
      if (el.type === 'text' || el.type === 'short_code') {
        base.font_size = (obj.fontSize || 14) * SCALE;
        base.font_family = obj.fontFamily || 'Helvetica';
      }
      if (el.type === 'text') {
        base.data_field = el.dataField || null;
        base.static_text = el.dataField ? null : el.staticText || '';
      }
      return base;
    });

    await api.patch(`/templates/${templateId}`, { layout: { page_size: 'A4', elements } });
    setSaveStatus('Saved!');
    setTimeout(() => setSaveStatus(''), 2000);
  }

  if (loadError) {
    return (
      <div className="page" style={{ maxWidth: 640 }}>
        <div className="alert alert-error">{loadError}</div>
        <button className="btn btn-secondary btn-sm" onClick={() => navigate('/app/templates')}>
          Back to templates
        </button>
      </div>
    );
  }

  return (
    <div className="page" style={{ maxWidth: 960 }}>
      <div className="row-between">
        <h1>{template ? template.name : 'Loading template…'}</h1>
        <div className="row">
          {saveStatus && <span className="muted">{saveStatus}</span>}
          <button className="btn btn-secondary btn-sm" onClick={() => navigate('/app/templates')}>
            Back to templates
          </button>
          <button className="btn btn-primary" onClick={saveLayout}>
            Save Layout
          </button>
        </div>
      </div>

      <div className="row" style={{ alignItems: 'flex-start', gap: '1.5rem' }}>
        <div className="stack">
          <div className="row">
            <button className="btn btn-secondary btn-sm" onClick={addTextField}>
              + Text field
            </button>
            <button className="btn btn-secondary btn-sm" onClick={addQrCode}>
              + QR code
            </button>
            <button className="btn btn-secondary btn-sm" onClick={addShortCode}>
              + Short code
            </button>
            <button className="btn btn-secondary btn-sm" onClick={() => addImagePlaceholder('image')}>
              + Logo
            </button>
            <button className="btn btn-secondary btn-sm" onClick={() => addImagePlaceholder('signature_image')}>
              + Signature
            </button>
          </div>
          <div style={{ border: '1px solid var(--color-border)', width: CANVAS_WIDTH }}>
            <canvas ref={canvasElRef} />
          </div>
          <p className="muted">Drag to reposition, drag corners to resize. Select Delete/Backspace to remove.</p>
        </div>

        <div className="card" style={{ width: 260 }}>
          <h3>Element Properties</h3>
          {!selected && <p className="muted">Select an element on the canvas to edit it.</p>}
          {selected && selected.type === 'text' && (
            <div className="stack">
              <div className="field">
                <label>Bound data field</label>
                <input
                  placeholder="e.g. holder_name"
                  value={selected.dataField}
                  onChange={(e) => updateSelectedDataField(e.target.value)}
                />
                <span className="field-hint">
                  Must match a key in the document data used at issuance. Leave blank for fixed text.
                </span>
              </div>
              {!selected.dataField && (
                <div className="field">
                  <label>Fixed text</label>
                  <input value={selected.staticText} onChange={(e) => updateSelectedStaticText(e.target.value)} />
                </div>
              )}
              <div className="field">
                <label>Font size</label>
                <input type="number" min={6} max={72} value={Math.round(selected.fabricObject.fontSize)} onChange={(e) => updateSelectedFontSize(e.target.value)} />
              </div>
              <button className="btn btn-danger btn-sm" onClick={() => removeElementByFabricObject(selected.fabricObject)}>
                Delete element
              </button>
            </div>
          )}
          {selected && selected.type !== 'text' && (
            <div className="stack">
              <p className="muted">Type: {selected.type.replace('_', ' ')}</p>
              <button className="btn btn-danger btn-sm" onClick={() => removeElementByFabricObject(selected.fabricObject)}>
                Delete element
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
