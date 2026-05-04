import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { motion, AnimatePresence } from 'framer-motion';
import { Upload, FileText, CheckCircle2, Loader2, Search } from 'lucide-react';
import { cn } from '../lib/utils';

const UploadSection = ({ onUpload, processing }) => {
  const [file, setFile] = useState(null);

  const onDrop = useCallback(acceptedFiles => {
    const droppedFile = acceptedFiles[0];
    setFile(droppedFile);
    onUpload(droppedFile);
  }, [onUpload]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'text/csv': ['.csv'] },
    multiple: false
  });

  return (
    <div className="space-y-6">
      <motion.div
        {...getRootProps()}
        whileHover={{ scale: 1.01 }}
        className={cn(
          "relative border-2 border-dashed rounded-3xl p-12 transition-all duration-300 cursor-pointer flex flex-col items-center justify-center gap-6 overflow-hidden",
          isDragActive 
            ? "border-primary bg-primary/5 shadow-[0_0_40px_rgba(59,130,246,0.1)] scale-105" 
            : "border-white/10 hover:border-white/20 bg-white/2"
        )}
      >
        <input {...getInputProps()} />
        
        {/* Animated Shimmer Effect during drag or processing */}
        {(isDragActive || processing) && (
          <motion.div
            initial={{ x: '-100%' }}
            animate={{ x: '100%' }}
            transition={{ duration: 2, repeat: Infinity, ease: 'linear' }}
            className="absolute inset-0 bg-gradient-to-r from-transparent via-primary/5 to-transparent skew-x-12"
          />
        )}

        <AnimatePresence mode="wait">
          {!file ? (
            <motion.div
              key="empty"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              className="flex flex-col items-center text-center gap-4"
            >
              <div className="p-5 bg-primary/10 rounded-full group-hover:bg-primary/20 transition-colors">
                <Upload className="w-10 h-10 text-primary" />
              </div>
              <div>
                <h3 className="text-xl font-bold">Upload CSV Dataset</h3>
                <p className="text-gray-500 mt-2">Drag and drop your file here or click to browse</p>
              </div>
            </motion.div>
          ) : (
            <motion.div
              key="file"
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              className="flex items-center gap-4 bg-white/5 p-4 rounded-2xl border border-white/10"
            >
              <FileText className="w-8 h-8 text-primary" />
              <div className="flex flex-col">
                <span className="font-medium">{file.name}</span>
                <span className="text-xs text-gray-500">{(file.size / 1024).toFixed(1)} KB</span>
              </div>
              {processing ? (
                <Loader2 className="w-5 h-5 animate-spin text-primary ml-4" />
              ) : (
                <CheckCircle2 className="w-5 h-5 text-risk-low ml-4" />
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </motion.div>

      {processing && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          className="glass p-6 rounded-2xl space-y-4"
        >
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Search className="w-5 h-5 text-primary animate-pulse" />
              <span className="text-sm font-medium">AI Scanning in progress...</span>
            </div>
            <span className="text-xs font-mono text-primary">SCANNING_KERNEL_v4.2</span>
          </div>
          <div className="h-1.5 bg-white/5 rounded-full overflow-hidden">
            <motion.div
              initial={{ width: 0 }}
              animate={{ width: '100%' }}
              transition={{ duration: 3 }}
              className="h-full bg-primary"
            />
          </div>
          <div className="flex justify-between text-[10px] font-mono text-gray-500">
            <span>[#] Analysing patterns...</span>
            <span>72% COMPLETE</span>
          </div>
        </motion.div>
      )}
    </div>
  );
};

export default UploadSection;
