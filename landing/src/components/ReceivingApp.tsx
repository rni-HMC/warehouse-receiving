"use client";

import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

const API_URL = import.meta.env.VITE_BACKEND_URL || "http://localhost:8000";

interface Worker {
  id: string;
  name: string;
  active: boolean;
}

interface Extracted {
  item_number?: string | null;
  barcode?: string | null;
  description?: string | null;
  pieces_per_pack?: number | null;
  packs_per_carton?: number | null;
  pieces_per_carton?: number | null;
  net_weight?: { value?: number; unit?: string } | null;
  gross_weight?: { value?: number; unit?: string } | null;
  dimensions?: { length?: number; width?: number; height?: number; unit?: string } | null;
  cartons_received?: number | null;
  bin_code?: string | null;
  uncertain_fields?: string[];
}

interface Match {
  decision?: string;
  product_id?: number | null;
  code?: string | null;
  name?: string | null;
  warnings?: string[];
}

interface Receipt {
  id: string;
  request_id: string;
  status: string;
  worker_id: string;
  photos: { sort_order: number; google_drive_url: string }[];
  extracted: Extracted | null;
  match: Match | null;
  bin: { bin_id: number | null; code: string | null } | null;
}

type Step = "home" | "capture" | "reading" | "review" | "receipt";

export default function ReceivingApp() {
  const [step, setStep] = useState<Step>("home");
  const [workers, setWorkers] = useState<Worker[]>([]);
  const [workersLoading, setWorkersLoading] = useState(true);
  const [workersError, setWorkersError] = useState<string | null>(null);
  const [selectedWorker, setSelectedWorker] = useState<Worker | null>(null);
  const [photos, setPhotos] = useState<{ url: string }[]>([]);
  const [receipt, setReceipt] = useState<Receipt | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let attempt = 0;
    const maxAttempts = 6;

    async function loadWorkers() {
      attempt += 1;
      try {
        const r = await fetch(`${API_URL}/api/workers`);
        if (!r.ok) {
          const data = await r.json().catch(() => ({}));
          throw new Error(data.detail || `${r.status} ${r.statusText}`);
        }
        const data: Worker[] = await r.json();
        setWorkers(data);
        setWorkersLoading(false);
      } catch (err) {
        if (attempt < maxAttempts) {
          setWorkersError("Waking up backend...");
          setTimeout(loadWorkers, 5000);
        } else {
          setWorkersError(String(err));
          setWorkersLoading(false);
        }
      }
    }

    loadWorkers();
  }, []);

  function startReceiving(worker: Worker) {
    setSelectedWorker(worker);
    setPhotos([]);
    setReceipt(null);
    setError(null);
    setStep("capture");
  }

  async function handleFiles(files: FileList | null) {
    if (!files) return;
    const newUrls = await Promise.all(
      Array.from(files).slice(0, 4 - photos.length).map((file) => fileToDataUrl(file))
    );
    setPhotos((prev) => [...prev, ...newUrls.map((url) => ({ url }))].slice(0, 4));
  }

  function updatePhotoUrl(index: number, url: string) {
    setPhotos((prev) => prev.map((p, i) => (i === index ? { ...p, url } : p)));
  }

  function removePhoto(index: number) {
    setPhotos((prev) => prev.filter((_, i) => i !== index));
  }

  async function submitPhotos() {
    if (!selectedWorker || photos.length === 0) return;
    setStep("reading");
    setError(null);

    try {
      const res = await fetch(`${API_URL}/api/receipts`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          request_id: `req-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
          worker_id: selectedWorker.id,
          photo_urls: photos.map((p) => p.url),
        }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: Receipt = await res.json();
      setReceipt(data);
      setStep("review");
    } catch (err) {
      setError(String(err));
      setStep("capture");
    }
  }

  async function confirmReceipt(confirmed: Extracted & { bin_code: string }) {
    if (!receipt) return;
    setSubmitting(true);
    setError(null);

    const totalQuantity =
      (confirmed.pieces_per_carton || 0) * (confirmed.cartons_received || 0);

    try {
      const res = await fetch(`${API_URL}/api/receipts/${receipt.id}/confirm`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          item_number: confirmed.item_number,
          barcode: confirmed.barcode,
          description: confirmed.description,
          pieces_per_pack: confirmed.pieces_per_pack,
          packs_per_carton: confirmed.packs_per_carton,
          pieces_per_carton: confirmed.pieces_per_carton,
          net_weight: confirmed.net_weight?.value,
          gross_weight: confirmed.gross_weight?.value,
          length: confirmed.dimensions?.length,
          width: confirmed.dimensions?.width,
          height: confirmed.dimensions?.height,
          cartons_received: confirmed.cartons_received,
          total_quantity: totalQuantity,
          unit_name: confirmed.unit_name || "ea",
          bin_id: receipt.bin?.bin_id,
          bin_code: confirmed.bin_code,
          sku_decision: receipt.match?.decision || "admin_review",
          matched_product_id: receipt.match?.product_id,
        }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: Receipt = await res.json();
      setReceipt(data);
      setStep("receipt");
    } catch (err) {
      setError(String(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-4">
      {step === "home" && (
        <HomeStep
          workers={workers}
          loading={workersLoading}
          error={workersError}
          onSelect={startReceiving}
        />
      )}
      {step === "capture" && selectedWorker && (
        <CaptureStep
          worker={selectedWorker}
          photos={photos}
          fileInputRef={fileInputRef}
          onFiles={handleFiles}
          onUrlChange={updatePhotoUrl}
          onRemove={removePhoto}
          onSubmit={submitPhotos}
          onBack={() => setStep("home")}
          error={error}
        />
      )}
      {step === "reading" && <ReadingStep worker={selectedWorker} />}
      {step === "review" && receipt && (
        <ReviewStep receipt={receipt} onConfirm={confirmReceipt} submitting={submitting} />
      )}
      {step === "receipt" && receipt && <ReceiptStep receipt={receipt} onDone={() => setStep("home")} />}
    </div>
  );
}

function HomeStep({
  workers,
  loading,
  error,
  onSelect,
}: {
  workers: Worker[];
  loading: boolean;
  error: string | null;
  onSelect: (w: Worker) => void;
}) {
  if (loading && !error)
    return <p className="text-center text-muted-foreground">Loading workers...</p>;
  if (error?.includes("Waking up backend"))
    return <p className="text-center text-amber-600">{error}</p>;
  if (error) return <p className="text-center text-red-500">Error: {error}</p>;
  if (workers.length === 0)
    return <p className="text-center text-muted-foreground">No active workers.</p>;

  return (
    <div className="space-y-3">
      <p className="text-center text-sm text-muted-foreground">Who&apos;s receiving?</p>
      {workers.map((w) => (
        <Button key={w.id} className="h-16 w-full text-lg" onClick={() => onSelect(w)}>
          {w.name}
        </Button>
      ))}
    </div>
  );
}

function CaptureStep({
  worker,
  photos,
  fileInputRef,
  onFiles,
  onUrlChange,
  onRemove,
  onSubmit,
  onBack,
  error,
}: {
  worker: Worker;
  photos: { url: string }[];
  fileInputRef: React.RefObject<HTMLInputElement>;
  onFiles: (files: FileList | null) => void;
  onUrlChange: (i: number, url: string) => void;
  onRemove: (i: number) => void;
  onSubmit: () => void;
  onBack: () => void;
  error: string | null;
}) {
  return (
    <div className="space-y-4">
      <p className="text-sm text-muted-foreground">
        Receiving as <strong>{worker.name}</strong>
      </p>
      <input
        ref={fileInputRef}
        type="file"
        accept="image/*"
        capture="environment"
        multiple
        className="hidden"
        onChange={(e) => onFiles(e.target.files)}
      />
      <Button
        className="h-16 w-full text-lg"
        onClick={() => fileInputRef.current?.click()}
        disabled={photos.length >= 4}
      >
        {photos.length === 0 ? "Take photo" : "Add another photo"}
      </Button>
      <p className="text-center text-xs text-muted-foreground">
        1–4 photos per receipt. Tap to take a photo or select from your phone.
      </p>

      {photos.map((p, i) => (
        <div key={i} className="space-y-2 rounded-md border p-2">
          {p.url.startsWith("data:") && (
            <img src={p.url} alt={`Photo ${i + 1}`} className="h-24 rounded object-cover" />
          )}
          <label htmlFor={`photo-url-${i}`} className="text-sm font-medium">
            Photo {i + 1}
          </label>
          <div className="flex gap-2">
            <Input
              id={`photo-url-${i}`}
              value={p.url}
              onChange={(e) => onUrlChange(i, e.target.value)}
              placeholder="https://... or paste a public image URL"
              className="text-xs"
            />
            <Button variant="destructive" size="sm" onClick={() => onRemove(i)}>
              ×
            </Button>
          </div>
        </div>
      ))}

      {error && <p className="text-sm text-red-500">{error}</p>}

      <div className="flex gap-2 pt-2">
        <Button variant="outline" className="flex-1" onClick={onBack}>
          Back
        </Button>
        <Button className="flex-1" onClick={onSubmit} disabled={photos.length === 0}>
          Read label
        </Button>
      </div>
    </div>
  );
}

function ReadingStep({ worker }: { worker: Worker | null }) {
  return (
    <div className="space-y-4 py-8 text-center">
      <div className="text-4xl">⏳</div>
      <p className="text-lg font-medium">Reading label...</p>
      <p className="text-sm text-muted-foreground">
        {worker ? worker.name : "Worker"} — this may take a few seconds.
      </p>
    </div>
  );
}

function ReviewStep({
  receipt,
  onConfirm,
  submitting,
}: {
  receipt: Receipt;
  onConfirm: (v: Extracted & { bin_code: string; unit_name: string; total_quantity: number | null }) => void;
  submitting: boolean;
}) {
  const extracted = receipt.extracted || ({} as Extracted);
  const [form, setForm] = useState({
    item_number: extracted.item_number || "",
    barcode: extracted.barcode || "",
    description: extracted.description || "",
    pieces_per_pack: extracted.pieces_per_pack ?? "",
    packs_per_carton: extracted.packs_per_carton ?? "",
    pieces_per_carton: extracted.pieces_per_carton ?? "",
    net_weight_value: extracted.net_weight?.value ?? "",
    gross_weight_value: extracted.gross_weight?.value ?? "",
    length: extracted.dimensions?.length ?? "",
    width: extracted.dimensions?.width ?? "",
    height: extracted.dimensions?.height ?? "",
    cartons_received: extracted.cartons_received ?? "",
    unit_name: "ea",
    bin_code: receipt.bin?.code || extracted.bin_code || "",
  });

  function update(path: keyof typeof form, value: unknown) {
    setForm((prev) => ({ ...prev, [path]: value }));
  }

  function submit() {
    onConfirm({
      item_number: form.item_number || null,
      barcode: form.barcode || null,
      description: form.description || null,
      pieces_per_pack: form.pieces_per_pack ? Number(form.pieces_per_pack) : null,
      packs_per_carton: form.packs_per_carton ? Number(form.packs_per_carton) : null,
      pieces_per_carton: form.pieces_per_carton ? Number(form.pieces_per_carton) : null,
      net_weight: form.net_weight_value ? { value: Number(form.net_weight_value), unit: "lb" } : null,
      gross_weight: form.gross_weight_value ? { value: Number(form.gross_weight_value), unit: "lb" } : null,
      dimensions:
        form.length || form.width || form.height
          ? {
              length: form.length ? Number(form.length) : null,
              width: form.width ? Number(form.width) : null,
              height: form.height ? Number(form.height) : null,
              unit: "in",
            }
          : null,
      cartons_received: form.cartons_received ? Number(form.cartons_received) : null,
      bin_code: form.bin_code,
    });
  }

  return (
    <div className="max-h-[75vh] space-y-2 overflow-y-auto pr-1">
      <p className="text-xs text-muted-foreground">
        Review everything before confirming. Red = missing, orange = uncertain.
      </p>

      <div className="space-y-0.5">
        <label className="text-xs font-medium text-muted-foreground">SKU match</label>
        <div className="rounded-md border p-2 text-xs">
          {receipt.match?.decision === "existing" ? (
            <>
              <p className="font-medium">Use existing SKU</p>
              <p className="text-muted-foreground">
                Code: {receipt.match.code || "none"} · Name: {receipt.match.name || "none"} · ID: {receipt.match.product_id}
              </p>
            </>
          ) : receipt.match?.decision === "new" ? (
            <>
              <p className="font-medium">Create new SKU</p>
              <p className="text-muted-foreground">Item: {receipt.extracted?.item_number || "—"}</p>
            </>
          ) : (
            <p className="font-medium">Ambiguous — please review</p>
          )}
          {(receipt.match?.warnings || []).map((w, i) => (
            <p key={i} className="mt-1 text-xs text-amber-600">
              ⚠ {w}
            </p>
          ))}
        </div>
      </div>

      <Field
        label="Item number"
        value={form.item_number}
        onChange={(v) => update("item_number", v)}
        status={fieldStatus("item_number", form.item_number, extracted)}
      />
      <Field
        label="Barcode"
        value={form.barcode}
        onChange={(v) => update("barcode", v)}
        status={fieldStatus("barcode", form.barcode, extracted)}
      />
      <Field label="Description" value={form.description} onChange={(v) => update("description", v)} />
      <Field
        label="Bin code"
        value={form.bin_code}
        onChange={(v) => update("bin_code", v)}
        status={fieldStatus("bin_code", form.bin_code, extracted)}
      />

      <div className="grid grid-cols-2 gap-2">
        <NumberField
          label="Pieces / pack"
          value={form.pieces_per_pack}
          onChange={(v) => update("pieces_per_pack", v)}
          status={fieldStatus("pieces_per_pack", form.pieces_per_pack, extracted)}
        />
        <NumberField
          label="Packs / carton"
          value={form.packs_per_carton}
          onChange={(v) => update("packs_per_carton", v)}
          status={fieldStatus("packs_per_carton", form.packs_per_carton, extracted)}
        />
      </div>
      <div className="grid grid-cols-2 gap-2">
        <NumberField
          label="Qty / carton"
          value={form.pieces_per_carton}
          onChange={(v) => update("pieces_per_carton", v)}
          status={fieldStatus("pieces_per_carton", form.pieces_per_carton, extracted)}
        />
        <NumberField
          label="Cartons received"
          value={form.cartons_received}
          onChange={(v) => update("cartons_received", v)}
          status={fieldStatus("cartons_received", form.cartons_received, extracted)}
        />
      </div>
      <div className="grid grid-cols-2 gap-2">
        <NumberField
          label="Total qty"
          value={form.pieces_per_carton && form.cartons_received ? Number(form.pieces_per_carton) * Number(form.cartons_received) : ""}
          onChange={() => {}}
          readOnly
        />
        <div className="space-y-0.5">
          <label className="text-xs font-medium text-muted-foreground">Unit</label>
          <select
            className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
            value={form.unit_name}
            onChange={(e) => update("unit_name", e.target.value)}
          >
            <option value="ea">ea</option>
            <option value="pk">pk</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <NumberField
          label="Net weight (lb)"
          value={form.net_weight_value}
          onChange={(v) => update("net_weight_value", v)}
          status={fieldStatus("net_weight", form.net_weight_value, extracted, {
            compare: () =>
              !form.net_weight_value ||
              !form.gross_weight_value ||
              Number(form.net_weight_value) <= Number(form.gross_weight_value),
          })}
        />
        <NumberField
          label="Gross weight (lb)"
          value={form.gross_weight_value}
          onChange={(v) => update("gross_weight_value", v)}
          status={fieldStatus("gross_weight", form.gross_weight_value, extracted)}
        />
      </div>

      <p className="text-xs font-medium text-muted-foreground">Dimensions (inches)</p>
      <div className="grid grid-cols-3 gap-2">
        <NumberField label="L" value={form.length} onChange={(v) => update("length", v)} status={fieldStatus("dimensions", form.length, extracted)} />
        <NumberField label="W" value={form.width} onChange={(v) => update("width", v)} status={fieldStatus("dimensions", form.width, extracted)} />
        <NumberField label="H" value={form.height} onChange={(v) => update("height", v)} status={fieldStatus("dimensions", form.height, extracted)} />
      </div>

      <Button className="h-14 w-full text-lg" disabled={submitting} onClick={submit}>
        {submitting ? "Saving..." : "Confirm receipt"}
      </Button>
    </div>
  );
}

function ReceiptStep({ receipt, onDone }: { receipt: Receipt; onDone: () => void }) {
  return (
    <div className="space-y-4 text-center">
      <div className="text-4xl">✅</div>
      <p className="text-lg font-medium">Saved. Not sent to Erply yet.</p>
      <div className="space-y-1 rounded-md border p-3 text-left text-sm">
        <p>
          <strong>Receipt:</strong> {receipt.request_id}
        </p>
        <p>
          <strong>SKU:</strong> {receipt.match?.code || "new sku"}
        </p>
        <p>
          <strong>Bin:</strong> {receipt.bin?.code || "—"}
        </p>
      </div>
      <Button className="h-14 w-full text-lg" onClick={onDone}>
        Receive another
      </Button>
    </div>
  );
}

function statusClass(status: FieldStatus) {
  if (status === "red") return "border-red-400 focus-visible:ring-red-300 bg-red-50";
  if (status === "orange") return "border-amber-400 focus-visible:ring-amber-300 bg-amber-50";
  return "";
}

function Field({
  label,
  value,
  onChange,
  status,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  status?: FieldStatus;
}) {
  return (
    <div className="space-y-0.5">
      <label className="text-xs font-medium text-muted-foreground">{label}</label>
      <Input value={value} onChange={(e) => onChange(e.target.value)} className={statusClass(status)} />
    </div>
  );
}

function NumberField({
  label,
  value,
  onChange,
  status,
  readOnly,
}: {
  label: string;
  value: string | number;
  onChange: (v: string) => void;
  status?: FieldStatus;
  readOnly?: boolean;
}) {
  return (
    <div className="space-y-0.5">
      <label className="text-xs font-medium text-muted-foreground">{label}</label>
      <Input
        type="number"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className={statusClass(status)}
        readOnly={readOnly}
      />
    </div>
  );
}

type FieldStatus = "red" | "orange" | "green";

function fieldStatus(
  fieldName: string,
  value: string | number | null | undefined,
  extracted: Extracted,
  opts?: { compare?: () => boolean }
): FieldStatus {
  if (value === "" || value === null || value === undefined) return "red";
  if (extracted.uncertain_fields?.includes(fieldName)) return "orange";
  if (opts?.compare && !opts.compare()) return "orange";
  return "green";
}

function fileToDataUrl(file: File, maxDimension = 1500, quality = 0.9): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = (e) => {
      const img = new Image();
      img.onload = () => {
        const canvas = document.createElement("canvas");
        let { width, height } = img;
        if (width > height && width > maxDimension) {
          height = Math.round((height * maxDimension) / width);
          width = maxDimension;
        } else if (height > maxDimension) {
          width = Math.round((width * maxDimension) / height);
          height = maxDimension;
        }
        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext("2d");
        if (!ctx) return reject(new Error("Canvas not supported"));
        ctx.drawImage(img, 0, 0, width, height);
        resolve(canvas.toDataURL("image/jpeg", quality));
      };
      img.onerror = reject;
      img.src = e.target?.result as string;
    };
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });
}
