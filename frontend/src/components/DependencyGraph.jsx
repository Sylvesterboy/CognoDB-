import { useEffect, useRef } from "react";
import * as d3 from "d3";

/**
 * Renders the dependency tree returned by /tree as a force-directed graph.
 * `highlighted` (a Set of package names, optional) lights up nodes that are
 * in the current blast-radius selection, so picking a vulnerability in the
 * panel below visibly "traces the fault line" through the graph above --
 * this is the one place the design spends its visual boldness.
 */
export default function DependencyGraph({ data, onNodeClick, highlighted, width = 640, height = 380 }) {
  const svgRef = useRef(null);

  useEffect(() => {
    if (!data || !data.nodes || data.nodes.length === 0) return;

    const svg = d3.select(svgRef.current);
    svg.selectAll("*").remove();

    const nodes = data.nodes.map((n) => ({ ...n }));
    const nodeByName = new Map(nodes.map((n) => [n.name, n]));
    const links = data.edges
      .filter((e) => nodeByName.has(e.source) && nodeByName.has(e.target))
      .map((e) => ({ ...e }));

    const simulation = d3
      .forceSimulation(nodes)
      .force(
        "link",
        d3
          .forceLink(links)
          .id((d) => d.name)
          .distance(70)
          .strength(0.35)
      )
      .force("charge", d3.forceManyBody().strength(-140))
      .force("center", d3.forceCenter(width / 2, height / 2))
      .force("collide", d3.forceCollide(22));

    const g = svg.append("g");

    const link = g
      .append("g")
      .selectAll("line")
      .data(links)
      .join("line")
      .attr("stroke", "var(--hairline-bright)")
      .attr("stroke-width", 1);

    const node = g
      .append("g")
      .selectAll("g")
      .data(nodes)
      .join("g")
      .style("cursor", "pointer")
      .call(
        d3
          .drag()
          .on("start", (event, d) => {
            if (!event.active) simulation.alphaTarget(0.2).restart();
            d.fx = d.x;
            d.fy = d.y;
          })
          .on("drag", (event, d) => {
            d.fx = event.x;
            d.fy = event.y;
          })
          .on("end", (event, d) => {
            if (!event.active) simulation.alphaTarget(0);
            d.fx = null;
            d.fy = null;
          })
      )
      .on("click", (_, d) => onNodeClick && onNodeClick(d.name));

    node
      .append("circle")
      .attr("r", (d) => (d.depth === 0 ? 12 : 6))
      .attr("fill", (d) => {
        if (d.depth === 0) return "var(--signal-cyan)";
        if (highlighted && highlighted.has(d.name)) return "var(--signal-red)";
        return d.crawled ? "#3a4552" : "#262d35";
      })
      .attr("stroke", (d) =>
        highlighted && highlighted.has(d.name) ? "var(--signal-critical)" : "var(--hairline-bright)"
      )
      .attr("stroke-width", (d) => (highlighted && highlighted.has(d.name) ? 2.5 : 1));

    node
      .append("text")
      .text((d) => d.name)
      .attr("x", 10)
      .attr("y", 4)
      .attr("font-family", "IBM Plex Mono, monospace")
      .attr("font-size", (d) => (d.depth === 0 ? 12 : 10))
      .attr("fill", (d) => (highlighted && highlighted.has(d.name) ? "var(--signal-red)" : "var(--ink-muted)"));

    node.append("title").text((d) => d.name);

    simulation.on("tick", () => {
      link
        .attr("x1", (d) => d.source.x)
        .attr("y1", (d) => d.source.y)
        .attr("x2", (d) => d.target.x)
        .attr("y2", (d) => d.target.y);
      node.attr("transform", (d) => `translate(${d.x},${d.y})`);
    });

    const zoom = d3.zoom().scaleExtent([0.4, 3]).on("zoom", (event) => {
      g.attr("transform", event.transform);
    });
    svg.call(zoom);

    return () => simulation.stop();
  }, [data, highlighted, width, height]);

  return (
    <div className="graph-wrap">
      <svg ref={svgRef} width={width} height={height} viewBox={`0 0 ${width} ${height}`} />
    </div>
  );
}
