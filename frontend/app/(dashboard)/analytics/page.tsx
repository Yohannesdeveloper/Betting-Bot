"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useDashboardLanguage } from "@/components/layout/LanguageContext";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { apiFetch } from "@/lib/api";
import type { AnalyticsOverview } from "@/types";

export default function AnalyticsPage() {
  const { t } = useDashboardLanguage();
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  const qs = new URLSearchParams({
    ...(dateFrom ? { date_from: new Date(dateFrom).toISOString() } : {}),
    ...(dateTo ? { date_to: new Date(dateTo).toISOString() } : {}),
  }).toString();

  const { data } = useQuery({
    queryKey: ["analytics-detail", qs],
    queryFn: () => apiFetch<AnalyticsOverview>(`/api/v1/analytics/overview${qs ? `?${qs}` : ""}`),
  });

  const { data: growth } = useQuery({
    queryKey: ["analytics-growth-90"],
    queryFn: () => apiFetch<{ date: string; new_users: number }[]>("/api/v1/analytics/growth?days=90"),
  });

  const m = data?.internal_metrics;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">{t("analyticsTitle")}</h1>
          <p className="text-sm text-muted-foreground">{t("analyticsSubtitle")}</p>
        </div>
        <div className="flex items-center gap-2">
          <Input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} className="w-40" />
          <Input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} className="w-40" />
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardHeader><CardDescription>{t("newThisWeek")}</CardDescription><CardTitle>{m?.new_users_this_week ?? 0}</CardTitle></CardHeader>
        </Card>
        <Card>
          <CardHeader><CardDescription>{t("newThisMonth")}</CardDescription><CardTitle>{m?.new_users_this_month ?? 0}</CardTitle></CardHeader>
        </Card>
        <Card>
          <CardHeader>
            <CardDescription>{t("deliverySuccessRate")}</CardDescription>
            <CardTitle>
              {m?.messages_sent ? `${Math.round((m.successful_deliveries / m.messages_sent) * 100)}%` : "0%"}
            </CardTitle>
          </CardHeader>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{t("trendTitle")}</CardTitle>
        </CardHeader>
        <CardContent className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={growth || []}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
              <XAxis dataKey="date" fontSize={12} />
              <YAxis fontSize={12} allowDecimals={false} />
              <Tooltip />
              <Bar dataKey="new_users" fill="#10b981" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>
    </div>
  );
}
