import React from 'react';

export const FieldMarkerLayer = ({ markers = [], onMarkerClick }) => {
  return (
    <g id="layerFieldMarkers">
      {markers.map((m) => (
        <g
          key={m.id}
          onClick={() => onMarkerClick && onMarkerClick(m)}
          className="cursor-pointer group"
        >
          <circle
            cx={m.x}
            cy={m.y}
            r={m.severe ? 9 : 6}
            fill={m.severe ? '#ef4444' : '#10b981'}
            stroke="#ffffff"
            strokeWidth="2"
            className="transition-transform group-hover:scale-125"
          />
          <text
            x={m.x + 12}
            y={m.y + 4}
            fill="#f8fafc"
            fontSize="10"
            fontWeight="600"
          >
            {m.name}
          </text>
        </g>
      ))}
    </g>
  );
};

export default FieldMarkerLayer;
