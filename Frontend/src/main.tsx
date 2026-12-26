import React from 'react';
import ReactDOM from 'react-dom/client';
import { App } from './App';
import { applyThemeClass, useWorkspaceStore } from '@/stores/workspaceStore';
import '@/styles/index.css';

applyThemeClass(useWorkspaceStore.getState().theme);

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
