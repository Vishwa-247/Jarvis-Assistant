import { FileText, ExternalLink } from 'lucide-react';
import { motion } from 'framer-motion';

export default function SourceCard({ source, index }) {
  const { text, score, metadata } = source;
  const filename = metadata?.filename || metadata?.source || `Source ${index + 1}`;
  const relevance = Math.round(score * 100);

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.1 }}
      className="bg-white dark:bg-dark-card border border-gray-200 dark:border-dark-border rounded-lg p-3 hover:shadow-md transition-shadow cursor-pointer group"
    >
      <div className="flex items-start gap-3">
        <div className="p-2 bg-primary-100 dark:bg-primary-900/30 rounded-lg">
          <FileText className="w-4 h-4 text-primary-600 dark:text-primary-400" />
        </div>
        
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className="text-xs font-medium text-primary-600 dark:text-primary-400">
              [{index + 1}]
            </span>
            <h4 className="text-sm font-medium text-gray-900 dark:text-white truncate">
              {filename}
            </h4>
            <ExternalLink className="w-3 h-3 text-gray-400 opacity-0 group-hover:opacity-100 transition-opacity" />
          </div>
          
          <p className="text-xs text-gray-600 dark:text-gray-400 mt-1 line-clamp-2">
            {text.substring(0, 150)}...
          </p>
          
          <div className="flex items-center gap-2 mt-2">
            <div className="flex-1 h-1 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
              <div 
                className="h-full bg-primary-500 rounded-full"
                style={{ width: `${relevance}%` }}
              />
            </div>
            <span className="text-xs text-gray-500 dark:text-gray-400">
              {relevance}% match
            </span>
          </div>
        </div>
      </div>
    </motion.div>
  );
}
