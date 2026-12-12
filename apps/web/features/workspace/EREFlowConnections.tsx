'use client';

import { useLayoutEffect, useRef } from 'react';

type Point = [number, number];

/**
 * Draws each claim input's link into the output, and the held-fixed inputs'
 * stubs. The verdicts on the links remain ordinary HTML.
 */
export default function EREFlowConnections() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useLayoutEffect(() => {
    const canvas = canvasRef.current;
    const plot = canvas?.parentElement;
    const target = plot?.querySelector<HTMLElement>('.ere-flow-outcome');
    const context = canvas?.getContext('2d');
    if (!canvas || !plot || !target || !context) return;
    const rows = Array.from(
      plot.querySelectorAll<HTMLElement>('.ere-flow-input'),
    );

    const draw = () => {
      const origin = plot.getBoundingClientRect();
      if (!origin.width || !origin.height) return;
      const scale = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.round(origin.width * scale);
      canvas.height = Math.round(origin.height * scale);
      context.setTransform(scale, 0, 0, scale, 0, 0);
      context.lineCap = 'round';
      context.lineJoin = 'round';

      const box = (element: Element | null) => {
        const bounds = element?.getBoundingClientRect();
        const left = (bounds?.left ?? 0) - origin.left;
        const top = (bounds?.top ?? 0) - origin.top;
        const width = bounds?.width ?? 0;
        const height = bounds?.height ?? 0;
        return {
          left,
          top,
          right: left + width,
          bottom: top + height,
          x: left + width / 2,
          y: top + height / 2,
        };
      };
      const stroke = (
        points: Point[],
        color: string,
        width: number,
        dash: number[] = [],
      ) => {
        context.strokeStyle = color;
        context.lineWidth = width;
        context.setLineDash(dash);
        context.beginPath();
        points.forEach(([x, y], index) =>
          index ? context.lineTo(x, y) : context.moveTo(x, y),
        );
        context.stroke();
      };
      const bend = (from: Point, to: Point, color: string) => {
        const pull = (to[0] - from[0]) * 0.5;
        context.strokeStyle = color;
        context.lineWidth = 3;
        context.setLineDash([]);
        context.beginPath();
        context.moveTo(...from);
        context.bezierCurveTo(
          from[0] + pull,
          from[1],
          to[0] - pull,
          to[1],
          ...to,
        );
        context.stroke();
      };
      const dot = (x: number, y: number, radius: number, color: string) => {
        context.setLineDash([]);
        context.fillStyle = color;
        context.beginPath();
        context.arc(x, y, radius, 0, Math.PI * 2);
        context.fill();
      };
      const ring = (x: number, y: number, color: string) => {
        dot(x, y, 4.5, getComputedStyle(target).backgroundColor);
        context.strokeStyle = color;
        context.lineWidth = 1.6;
        context.stroke();
      };
      const head = (x: number, y: number, down: boolean, color: string) => {
        context.fillStyle = color;
        context.beginPath();
        if (down) {
          context.moveTo(x, y);
          context.lineTo(x - 7.5, y - 11);
          context.lineTo(x + 7.5, y - 11);
        } else {
          context.moveTo(x, y);
          context.lineTo(x - 11, y - 7.5);
          context.lineTo(x - 11, y + 7.5);
        }
        context.fill();
      };

      const output = box(target);
      const vertical =
        getComputedStyle(plot).getPropertyValue('--ere-axis').trim() ===
        'vertical';
      const single = rows.length === 1;
      const links = rows.map((row) => ({
        node: box(row.querySelector('.ere-flow-node')),
        link: box(row.querySelector('.ere-flow-link')),
        badge: box(row.querySelector('.ere-flow-badge')),
        omitted: row.dataset.status === 'omitted',
        color: getComputedStyle(row.querySelector('.ere-flow-wire') ?? row)
          .color,
      }));
      const kept = links.filter((link) => !link.omitted);

      if (vertical && single) {
        // Down from the input, through the verdict, into the output.
        const [{ node, badge, omitted, color }] = links;
        if (omitted) {
          const end = Math.min(
            node.bottom + 2 * (badge.y - node.bottom),
            output.top - 12,
          );
          stroke(
            [
              [badge.x, node.bottom],
              [badge.x, end],
            ],
            color,
            2,
            [6, 6],
          );
          ring(badge.x, end, color);
        } else {
          stroke(
            [
              [badge.x, node.bottom],
              [badge.x, output.top - 10],
            ],
            color,
            3,
          );
          head(badge.x, output.top, true, color);
        }
      } else if (vertical) {
        // A spine at the left gathers the kept inputs into the output.
        const spine = 11;
        for (const { node, color } of kept) {
          stroke(
            [
              [node.left, node.y],
              [spine, node.y],
            ],
            color,
            3,
          );
        }
        if (kept.length) {
          const color = kept[0].color;
          const top = Math.min(...kept.map(({ node }) => node.y));
          stroke(
            [
              [spine, top],
              [spine, output.y],
              [output.left - 10, output.y],
            ],
            color,
            3,
          );
          head(output.left, output.y, false, color);
        }
      } else {
        // Across: each link leaves its input and bends into the output.
        let lane = -(kept.length - 1) / 2;
        for (const { node, link, badge, omitted, color } of links) {
          const start: Point = [node.right, node.y];
          if (omitted) {
            const end = Math.min(
              single
                ? node.right + 2 * (badge.x - node.right)
                : link.right + 36,
              output.left - 14,
            );
            stroke([start, [end, node.y]], color, 2, [6, 6]);
            dot(...start, 3.5, color);
            ring(end, node.y, color);
            continue;
          }
          const y = output.y + (single ? 0 : lane++ * 10);
          const tip = output.left - 10;
          if (Math.abs(node.y - y) < 1.5) {
            stroke([start, [tip, y]], color, 3);
          } else {
            const run = Math.min(link.right + 10, tip - 40);
            stroke([start, [run, node.y]], color, 3);
            bend([run, node.y], [tip, y], color);
          }
          dot(...start, 4.5, color);
          head(output.left, y, false, color);
        }
      }

      // The held-fixed inputs feed the output from below.
      const faint = getComputedStyle(target).borderTopColor;
      for (const stub of plot.querySelectorAll('.ere-flow-stub')) {
        const { x, top } = box(stub);
        if (top > output.bottom)
          stroke(
            [
              [x, top - 1],
              [x, output.bottom + 1],
            ],
            faint,
            2,
            [0.5, 4.5],
          );
      }
      canvas.dataset.drawn = String(rows.length);
    };

    draw();
    // Opening the held-fixed list can move the output without resizing it.
    plot.addEventListener('toggle', draw, true);
    const observer = new ResizeObserver(draw);
    observer.observe(plot);
    observer.observe(target);
    for (const row of rows) observer.observe(row);
    return () => {
      plot.removeEventListener('toggle', draw, true);
      observer.disconnect();
    };
  });

  return (
    <canvas
      ref={canvasRef}
      className="ere-flow-connections"
      aria-hidden="true"
    />
  );
}
