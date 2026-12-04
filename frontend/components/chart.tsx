"use client";
import { useEffect, useRef } from "react";
import * as echarts from "echarts/core";
import { LineChart, BarChart, ScatterChart } from "echarts/charts";
import {
  GridComponent,
  TooltipComponent,
  AriaComponent,
  LegendComponent,
  MarkAreaComponent,
} from "echarts/components";
import { SVGRenderer } from "echarts/renderers";
echarts.use([
  LineChart,
  BarChart,
  ScatterChart,
  GridComponent,
  TooltipComponent,
  AriaComponent,
  LegendComponent,
  MarkAreaComponent,
  SVGRenderer,
]);
export default function Chart({
  option,
  label,
  onSelect,
  height = 260,
}: {
  option: echarts.EChartsCoreOption;
  label: string;
  onSelect?: (name: string) => void;
  height?: number;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current) return;
    const chart = echarts.init(ref.current, undefined, { renderer: "svg" });
    chart.setOption({
      ...option,
      animation: false,
      textStyle: {
        fontFamily: "var(--font-geist-sans), sans-serif",
        fontSize: 14,
        color: "#526171",
      },
      aria: { enabled: true, label: { description: label } },
    });
    chart.on("click", (p) => {
      if (onSelect) onSelect(p.name);
    });
    const observer = new ResizeObserver(() => chart.resize());
    observer.observe(ref.current);
    return () => {
      observer.disconnect();
      chart.dispose();
    };
  }, [option, onSelect, label]);
  return (
    <div
      ref={ref}
      role="img"
      aria-label={label}
      style={{ height, width: "100%", minWidth: 0 }}
    />
  );
}
