"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Trash2, Upload } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { useDashboardLanguage } from "@/components/layout/LanguageContext";
import { EmptyState } from "@/components/shared/EmptyState";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api";

interface MediaAsset {
  id: string;
  file_name: string;
  public_url: string;
  media_type: string;
  file_size_bytes: number;
}

export default function MediaPage() {
  const { t } = useDashboardLanguage();
  const qc = useQueryClient();
  const [mediaType, setMediaType] = useState("image");
  const [file, setFile] = useState<File | null>(null);

  const { data: assets } = useQuery({
    queryKey: ["media-assets"],
    queryFn: () => apiFetch<MediaAsset[]>("/api/v1/media"),
  });

  const uploadMedia = useMutation({
    mutationFn: async () => {
      if (!file) return;
      const fd = new FormData();
      fd.append("file", file);
      fd.append("media_type", mediaType);
      return apiFetch("/api/v1/media", { method: "POST", body: fd });
    },
    onSuccess: () => {
      toast.success("Media uploaded.");
      setFile(null);
      qc.invalidateQueries({ queryKey: ["media-assets"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  const deleteMedia = useMutation({
    mutationFn: (id: string) => apiFetch(`/api/v1/media/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      toast.success("Media deleted.");
      qc.invalidateQueries({ queryKey: ["media-assets"] });
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">{t("mediaTitle")}</h1>
        <p className="text-sm text-muted-foreground">{t("mediaSubtitle")}</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{t("uploadAsset")}</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap items-center gap-3">
          <select
            className="h-9 rounded-md border border-border bg-card px-3 text-sm"
            value={mediaType}
            onChange={(e) => setMediaType(e.target.value)}
          >
            <option value="image">{t("imageType")}</option>
            <option value="video">{t("videoType")}</option>
            <option value="document">{t("documentType")}</option>
          </select>
          <input type="file" onChange={(e) => setFile(e.target.files?.[0] || null)} className="text-sm" />
          <Button onClick={() => uploadMedia.mutate()} disabled={!file || uploadMedia.isPending}>
            <Upload className="h-4 w-4" /> {t("uploadBtn")}
          </Button>
        </CardContent>
      </Card>

      {!assets?.length ? (
        <EmptyState title={t("noMediaTitle")} description={t("noMediaDesc")} />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {assets.map((a) => (
            <Card key={a.id}>
              <CardHeader className="flex-row items-center justify-between space-y-0">
                <CardTitle className="text-sm truncate">{a.file_name}</CardTitle>
                <Button size="icon" variant="ghost" aria-label={t("delete")} onClick={() => deleteMedia.mutate(a.id)}>
                  <Trash2 className="h-4 w-4 text-destructive" />
                </Button>
              </CardHeader>
              <CardContent className="text-xs text-muted-foreground space-y-1">
                <div>{a.media_type} • {(a.file_size_bytes / 1024).toFixed(1)} KB</div>
                <div className="font-mono truncate">ID: {a.id}</div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
