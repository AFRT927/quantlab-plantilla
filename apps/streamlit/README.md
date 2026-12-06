# Apps Streamlit
Una carpeta por app. Para agregar una app externa: cópiala aquí y ejecuta `lab sync`.
- Sin `requirements.txt`/`pyproject.toml` → usa el entorno compartido `apps`.
- Con dependencias propias → `lab sync` le crea un entorno local aislado.
El archivo `lab.toml` (generado) define `env` y `entry`. Ejecutar: `lab run <app>`.
