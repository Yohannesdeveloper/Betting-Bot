"use client";

import { Download } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { useDashboardLanguage } from "@/components/layout/LanguageContext";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { apiDownload } from "@/lib/api";

export default function ReportsPage() {
  const { t } = useDashboardLanguage();
  const [reportType, setReportType] = useState("user_registration");
  const [format, setFormat] = useState("xlsx");
  const [period, setPeriod] = useState("monthly");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleExport() {
    setLoading(true);
    try {
      const blob = await apiDownload("/api/v1/reports/export", {
        report_type: reportType,
        format,
        period,
        ...(period === "custom" && dateFrom ? { date_from: new Date(dateFrom).toISOString() } : {}),
        ...(period === "custom" && dateTo ? { date_to: new Date(dateTo).toISOString() } : {}),
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${reportType}_${period}.${format}`;
      a.click();
      URL.revokeObjectURL(url);
      toast.success("Report generated.");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Export failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">{t("reportsTitle")}</h1>
        <p className="text-sm text-muted-foreground">{t("reportsSubtitle")}</p>
      </div>

      <Card className="max-w-2xl">
        <CardHeader>
          <CardTitle>{t("exportConfigTitle")}</CardTitle>
          <CardDescription>{t("exportConfigDesc")}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-3">
            <select className="h-9 rounded-md border border-border bg-card px-3 text-sm" value={reportType} onChange={(e) => setReportType(e.target.value)}>
              <option value="user_registration">{t("reportReg")}</option>
              <option value="user_activity">{t("reportActivity")}</option>
              <option value="subscriptions">{t("reportSubs")}</option>
              <option value="message_delivery">{t("reportDelivery")}</option>
              <option value="verified_integrations">{t("reportIntegrations")}</option>
            </select>

            <select className="h-9 rounded-md border border-border bg-card px-3 text-sm" value={period} onChange={(e) => setPeriod(e.target.value)}>
              <option value="daily">{t("periodDaily")}</option>
              <option value="weekly">{t("periodWeekly")}</option>
              <option value="monthly">{t("periodMonthly")}</option>
              <option value="custom">{t("periodCustom")}</option>
            </select>

            <select className="h-9 rounded-md border border-border bg-card px-3 text-sm" value={format} onChange={(e) => setFormat(e.target.value)}>
              <option value="xlsx">{t("formatXlsx")}</option>
              <option value="csv">{t("formatCsv")}</option>
            </select>
          </div>

          {period === "custom" && (
            <div className="flex gap-3">
              <Input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
              <Input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
            </div>
          )}

          <Button onClick={handleExport} disabled={loading}>
            <Download className="h-4 w-4" /> {loading ? t("generating") : t("downloadReport")}
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
