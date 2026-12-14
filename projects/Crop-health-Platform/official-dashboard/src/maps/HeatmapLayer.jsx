import React from 'react';

export const HeatmapLayer = ({ clusters = [] }) => {
  const defaultClusters = clusters.length > 0 ? clusters : [
    { id: 'c1', cx: 450, cy: 310, r: 140, color: 'rgba(239, 68, 68, 0.35)' },
    { id: 'c2', cx: 380, cy: 240, r: 100, color: 'rgba(245, 158, 11, 0.25)' },
    { id: 'c3', cx: 530, cy: 390, r: 110, color: 'rgba(245, 158, 11, 0.25)' },
  ];

  return (
    <g id="layerHeatmap">
      {defaultClusters.map((c) => (
        <circle
          key={c.id}
          cx={c.cx}
          cy={c.cy}
          r={c.r}
          fill={c.color}
          className="filter blur-[8px]"
        />
      ))}
    </g>
  );
};

export default HeatmapLayer;
