import '@frame/core/styles.css';
import './tokens.css';
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './App';
import { connect } from './data/client';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App blocks={connect()} />
  </StrictMode>,
);
