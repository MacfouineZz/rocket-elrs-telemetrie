# Câblage Pi 2 ↔ Micro TX BetaFPV (validé : lien établi)

Prise du module : GH1.25 3 broches (GND, 5V, CRSF). Ordre des broches à vérifier au multimètre (non précisé par la doc).

| Raspberry Pi 2 | Module TX |
|---|---|
| broche 6 (GND) | GND |
| broche 10 (GPIO15, RX) | CRSF |
| broche 8 (GPIO14, TX) via **1 kΩ** | CRSF (même point) |
| broches 2/4 (5V) | **rien** (5V du module jamais sur le Pi) |

```
Pi broche 6  ────────────────────────────── GND   (module)
Pi broche 10 ───────────────┐
                            ├────────────── CRSF  (module)
Pi broche 8  ──[ 1 kΩ ]─────┘
```

## Alimentation et réglages
- Module TX : XT30 en 5-12 V (2S max, **jamais 3S**), séparé du Pi. **Antenne vissée avant la mise sous tension.**
- Puissance réglée à **100 mW** (bouton + écran OLED). Le ventilateur ne démarre qu'à partir de 250 mW.
- RP1 : 5 V + GND. Même phrase d'association et même version ELRS 3.x que le TX.
- CRSF : 400 000 bauds, 8N1, non inversé, demi-duplex (le Pi reçoit l'écho de ses propres trames, ignoré par le script).
