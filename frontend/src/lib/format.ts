export function formatKg(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "0 kg";
  }
  return `${new Intl.NumberFormat("id-ID", {
    minimumFractionDigits: 0,
    maximumFractionDigits: digits,
  }).format(value)} kg`;
}

export function formatIdr(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "Rp 0";
  }
  return new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0,
  }).format(value);
}

export function formatNumber(value: number | null | undefined, digits = 2): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "0";
  }
  return new Intl.NumberFormat("id-ID", {
    minimumFractionDigits: 0,
    maximumFractionDigits: digits,
  }).format(value);
}

export function formatPct(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "0%";
  }
  return `${new Intl.NumberFormat("id-ID", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(value)}%`;
}

export function formatDateTimeId(iso: string | null | undefined): string {
  if (!iso) {
    return "-";
  }
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) {
    return iso;
  }
  return new Intl.DateTimeFormat("id-ID", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(d);
}

export function formatMaterialLabel(material: string): string {
  const map: Record<string, string> = {
    HDPE: "HDPE (Polietilena Densitas Tinggi)",
    PP: "PP (Polipropilena)",
    LDPE: "LDPE (Film Polietilena)",
    PET: "PET (Polietilena Tereftalat)",
    PVC: "PVC (Polivinil Klorida)",
    Multilayer_Plastic: "Plastik Multilayer / Laminasi",
    Biomassa_Sekam_Bagasse: "Biomassa Sekam & Bagasse",
    Palet_Kayu_Industri: "Palet Kayu Industri",
  };
  return map[material] ?? material.replaceAll("_", " ");
}

export function formatSuitabilityLabel(cls: string): string {
  const map: Record<string, string> = {
    Layak_Langsung_Olah: "Layak Langsung Olah",
    Perlu_PreSorting_Cuci: "Perlu Pre-Sorting & Pencucian",
    Tidak_Sesuai_Risiko_Kontaminasi: "Tidak Sesuai (Risiko Kontaminasi)",
  };
  return map[cls] ?? cls.replaceAll("_", " ");
}
