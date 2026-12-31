import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';
export default defineConfig(({mode}) => {
  const env=loadEnv(mode,process.cwd(),'');
  const target=env.OM_API_URL || 'http://127.0.0.1:8000';
  const proxy=Object.fromEntries(['/api','/health'].map(path=>[path,{target,changeOrigin:true}]));
  return {plugins:[react()],build:{rollupOptions:{output:{manualChunks(id){if(id.includes('node_modules')){if(id.includes('/recharts/')||id.includes('/d3-'))return 'charts';if(id.includes('/react/')||id.includes('/react-dom/')||id.includes('/scheduler/'))return 'react';}}}}},server:{port:5173,strictPort:true,proxy},preview:{port:4173,strictPort:true,proxy}};
});
