# Consulta Acciones

Consulta de acciones comerciales por código o nombre de fantasía. Muestra cada acción vigente, grupo Chess, productos, escalas de bultos, porcentajes, vigencia, tope y renovación. No acumula descuentos ni presupone coexistencia. Las condiciones adicionales requieren validación antes de aplicar.

## Ejecutar

```
pip install -r requirements.txt
streamlit run app.py
```

## Actualizar la fuente

El archivo `data/verified_actions.json` es la fuente compartida por las tres aplicaciones. Se genera con las acciones y grupos consultados en Chess; el generador exige cubrir todos los IDs esperados, sin duplicados, y todos los grupos y códigos de cliente. No publicar fichas de acción parciales. Si la membresía de un grupo no puede verificarse, solo se permite una excepción explícita con `--pending-group ID`: las fichas se conservan con alcance pendiente de verificación, sin lista inferida, y no participan de la consulta de elegibilidad. El tablero informa la cobertura exacta.

Al corte 22/12/2026: 147/147 fichas vigentes, 53/54 grupos, 144/147 acciones con alcance verificado. El grupo 2996 y las acciones 2800, 2801 y 2802 quedan pendientes.

```
python build_verified_snapshot.py RUTA_RELEVAMIENTO --as-of AAAA-MM-DD
python -m unittest discover -s tests -v
```

Las exportaciones de noviembre se conservan como archivo histórico y no alimentan el tablero actual.
