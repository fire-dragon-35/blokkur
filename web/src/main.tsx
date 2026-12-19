import '@fontsource/cinzel/latin-500.css';
import './ui/tokens.css';
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './App';
import { connectBlocks } from './data/blocks-repository';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App blocks={connectBlocks()} />
  </StrictMode>,
);
