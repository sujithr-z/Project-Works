import React, { useState, useRef } from 'react';
import { useTranslation } from 'react-i18next';

const CameraCapture = ({ onCapture }) => {
  const { t } = useTranslation();
  const fileInputRef = useRef(null);
  const [preview, setPreview] = useState(null);
  const [isDragging, setIsDragging] = useState(false);

  const handleFile = (file) => {
    if (!file || !file.type.startsWith('image/')) return;
    const reader = new FileReader();
    reader.onload = (e) => setPreview(e.target.result);
    reader.readAsDataURL(file);
    if (onCapture) onCapture(file);
  };

  const handleInputChange = (e) => {
    const file = e.target.files?.[0];
    if (file) handleFile(file);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) handleFile(file);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const triggerInput = () => {
    fileInputRef.current?.click();
  };

  return (
    <div className="w-full space-y-3">
      <input
        type="file"
        ref={fileInputRef}
        onChange={handleInputChange}
        accept="image/*"
        capture="environment"
        className="hidden"
      />

      <div
        onClick={triggerInput}
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        className={`border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-all duration-200 ${
          isDragging
            ? 'border-green-500 bg-green-50'
            : 'border-emerald-300 bg-gradient-to-b from-white to-emerald-50/40 hover:bg-emerald-50/60'
        }`}
      >
        {preview ? (
          <div className="relative group">
            <img
              src={preview}
              alt="Leaf Specimen Preview"
              className="w-full h-48 object-cover rounded-lg shadow-sm"
            />
            <div className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 flex items-center justify-center rounded-lg transition-opacity">
              <span className="text-white text-xs font-semibold bg-black/60 px-3 py-1.5 rounded-full">
                📷 Retake Photo
              </span>
            </div>
          </div>
        ) : (
          <div className="flex flex-col items-center gap-2">
            <div className="w-14 h-14 rounded-full bg-emerald-100 flex items-center justify-center text-2xl text-emerald-700 shadow-inner">
              📷
            </div>
            <h4 className="text-sm font-bold text-gray-800">
              {t('diagnose.captureHeading') || 'Take or Upload Photo'}
            </h4>
            <p className="text-xs text-gray-500 max-w-xs">
              {t('diagnose.dropzoneSub') || 'Tap to open camera or drag & drop leaf picture here'}
            </p>
            <span className="inline-flex items-center gap-1 text-[11px] font-medium text-amber-800 bg-amber-100/80 px-2.5 py-0.5 rounded-full mt-1">
              ⚠️ {t('diagnose.warnLighting') || 'Make sure lighting is bright'}
            </span>
          </div>
        )}
      </div>
    </div>
  );
};

export default CameraCapture;