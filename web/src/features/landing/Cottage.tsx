import cottage from './cottage.png';
import styles from './Landing.module.css';

export function Cottage() {
  return (
    <div aria-hidden="true" className={styles.art}>
      <img src={cottage} width={142} height={164} alt="" className={styles.cottage} />
      {[0, 1, 2, 3].map((n) => (
        <span key={n} className={styles.smoke} />
      ))}
    </div>
  );
}
