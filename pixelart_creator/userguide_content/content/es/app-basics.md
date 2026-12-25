<!-- surface-only: bundle — contenido de orientación en la app; solo cubierto ligeramente por el texto de index.md del sitio, sin página dedicada por diseño -->
# Primeros pasos y el espacio de trabajo

![PixelArt Creator](pac-logo.png)

Bienvenido a **PixelArt Creator** — un estudio de pixel art de escritorio con un lienzo
de 8K, un sistema de capas no destructivo, una línea de tiempo de animación, un editor
de tileset/mapa de tiles, una canalización de exportación, automatización y scripting,
ayudas visuales y herramientas de nube y colaboración. Este tema te orienta en el espacio de
trabajo para que el resto de la guía tenga sentido.

## La ventana principal de un vistazo

- **Barra de menús** (arriba) — el punto de entrada a cada comando, agrupado en menús
  como **Archivo**, **Editar**, **Ver**, **Nube** y **Ayuda**. La Guía del usuario
  integrada que estás leyendo ahora se abre desde **Ayuda ▸ Guía del usuario** (o
  pulsando **F1**).
- **Lienzo** (centro) — la superficie de dibujo. Consulta
  [El lienzo: zoom, desplazamiento y la cuadrícula](canvas-and-view.md).
- **Paneles acoplables** (laterales) — el panel de capas, la línea de tiempo de
  animación, el panel Editor de tileset y los paneles de nube/colaboración. La mayoría de los
  paneles se pueden activar o desactivar y organizar según tu flujo de trabajo.
- **Barra de estado** (abajo) — indicadores de progreso para
  trabajo en segundo plano (exportación, preparación de reproducción, guardados en la
  nube) y avisos breves.

## Documentos y pestañas

Cada dibujo abierto es un **documento** que se muestra en su propia **pestaña**. Un
documento tiene un tamaño, un modo de color (**RGBA** o **Indexado**), una paleta, un
árbol de capas y — si lo animas — una lista de fotogramas. Puedes mantener varios
documentos abiertos a la vez; consulta
[Múltiples lienzos (artboards)](multi-canvas.md). Los documentos se guardan como
archivos de proyecto **`.pixproj`**, el formato de guardado validado y versionado que
usa toda la aplicación (y la capa de nube).

El nombre de archivo de un proyecto guardado termina siempre en `.pixproj`, en
minúsculas: el editor añade o ajusta esa terminación si el nombre que indicas no la
tiene. Si el archivo que va a escribir entonces es distinto del que has indicado y
ya existe, el editor pregunta **¿Reemplazar archivo?** antes de escribir nada.
**Reemplazar** guarda tu proyecto sobre ese archivo. **Cancelar** deja el archivo
como estaba y no guarda tu proyecto; es el botón predeterminado, y pulsar **Esc** o
cerrar el aviso hace lo mismo.

## Deshacer y rehacer

Casi cualquier edición — pintar, un cambio de capa, una transformación, una edición de
fotograma, una ejecución de automatización — se apila en la **pila de deshacer** del
documento como **exactamente un** paso. **Deshacer** revierte el último paso y
**Rehacer** vuelve a aplicarlo. El historial de deshacer es **por pestaña**, así que
deshacer en un documento nunca afecta a otro. Un puñado de acciones intencionalmente
**no** se pueden deshacer porque son estado de vista, no ediciones: seleccionar o
recorrer un fotograma, activar el papel cebolla, añadir una guía y abrir los paneles de
nube/colaboración.

## Temas (estilo, claro y oscuro)

Todo lo relativo al aspecto de la aplicación está en el menú **Tema**. Cada elección
se aplica al instante y se recuerda la próxima vez que inicies la aplicación.

- **Estilo** — un submenú con tres estilos visuales: **Washi & Kintsugi** (el
  predeterminado), **Edo Night** y **Arcade Kikko**. Cada uno es un aspecto completo
  para paneles, diálogos, bordes y las zonas decorativas de la ventana.
- **Light** / **Dark** (Claro / Oscuro) — el modo de color, que se elige
  independientemente del estilo. Todos los paneles, diálogos, superposiciones y esta
  Guía del usuario se renderizan correctamente y siguen siendo legibles en ambos. Los
  colores se definen una sola vez por rol, así que el tema es coherente en todas
  partes.
- **Usar fuente del sistema** — cambia la interfaz de la
  tipografía de píxeles incluida (Nifen Art) a la fuente de interfaz de tu sistema
  operativo.
- **Interfaz de píxel perfecto** — activada de forma
  predeterminada. Escala la interfaz solo por números enteros, de modo que el pixel
  art se mantiene nítido en pantallas con escala fraccionaria (por ejemplo 125 % o
  150 %). El cambio se aplica la próxima vez que inicies la aplicación.

## Versión y Acerca de

El título de la ventana siempre muestra **PixelArt Creator** seguido de la
versión en ejecución — el número exacto de tu compilación — sin ningún paso
adicional para encontrarla. Para ver el panorama completo, elige
**Ayuda ▸ Acerca de PixelArt Creator** (en macOS: el menú de la aplicación,
junto a Salir — la plataforma coloca la entrada ahí). El diálogo Acerca de
muestra el nombre de la aplicación, su versión (seleccionable, para poder
copiarla a mano), la licencia, enlaces al repositorio de código fuente, al
sitio de documentación y a la página de versiones, y un botón **Copiar** que
coloca la versión junto con tu sistema operativo, Python y las versiones de
Qt/PySide6 en el portapapeles en una sola línea — lista para pegar
directamente en un informe de errores.

## Idioma

La interfaz es completamente traducible. Cuando cambias el idioma activo, cada menú,
etiqueta y mensaje se retraduce en vivo — no necesitas reiniciar. El marco de esta Guía
del usuario (su título, las etiquetas de sección, el cuadro de búsqueda y la
navegación) sigue el idioma activo; el contenido de la guía se muestra en tu idioma
cuando hay una versión localizada incluida, y si no, recae en el texto predeterminado
(inglés).

## Atajos de teclado

Esta es la tabla completa de los atajos de teclado de la aplicación — cada tecla
de herramienta, ambos alternadores, las dos formas de vaciar una selección y las
acciones básicas de archivo/edición/ayuda. Cualquier otra página de esta guía que
mencione un atajo de teclado enlaza de vuelta a esta tabla en vez de repetirla.

| Atajo | Acción |
| --- | --- |
| **A** | Herramienta Lápiz — pintura de píxeles a mano alzada. |
| **Shift+A** | Herramienta Selector de color — toma un color del lienzo. |
| **Q** | Herramienta Borrador. |
| **S** | Herramienta Rectángulo. |
| **W** | Herramienta Línea. |
| **Shift+W** | Herramienta Elipse. |
| **D** | Herramienta Selección rectangular. |
| **F** | Herramienta Relleno. |
| **Shift+F** | Herramienta Dither. |
| **E** | Herramienta Selección de lazo (a mano alzada). |
| **Shift+E** | Herramienta Varita mágica (color contiguo). |
| **Shift+S** | Alterna **Formas rellenas**, compartido por las herramientas rectángulo y elipse. |
| **Shift+R** | Alterna **Pixel Perfect** en la vista de lienzo de cada pestaña abierta. |
| **Shift+Q** | Vacía el contenido de la selección. |
| **Delete** | Vacía el contenido de la selección (un segundo atajo para la misma acción). |
| **Ctrl+N** | Nuevo documento. |
| **Ctrl+O** | Abrir un proyecto existente. |
| **Ctrl+S** | Guardar el proyecto activo. |
| **Ctrl+Z** | Deshacer la última operación reversible. |
| **Ctrl+Y** | Rehacer la última operación deshecha. |
| **F1** | Abrir esta Guía del usuario. |

Las once teclas de herramienta de arriba están en la fila central del teclado y
sus vecinas por diseño, así que tu mano nunca tiene que salir de la posición de
escritura mientras dibujas. **Shift+Q** y **Delete** hacen lo mismo — vaciar el
contenido de una selección —, así que sirve el que tengas más cerca la mano.

Unos pocos atajos más viven en la página a la que pertenecen, porque solo tienen
sentido una vez que conoces la función: **Ctrl+Shift+E** abre Exportación, ver
[Exportación y canalización](export-and-pipeline.md); **Ctrl++** / **Ctrl+-**
hacen zoom en el lienzo, y los gestos de puntero que desplazan, hacen zoom y
eligen color con la rueda o el clic central, ver [El lienzo](canvas-and-view.md);
**Ctrl+A** / **Ctrl+I** / **Ctrl+Shift+A** / **Shift+H** / **Shift+V** y los
gestos de arrastre de selección, ver
[Selección y movimiento/copia flotante](selection-and-transform.md);
**Ctrl+wheel**, **Ctrl+middle-click**, **Ctrl+left-click** y
**Ctrl+right-click** en la línea de tiempo, ver
[La línea de tiempo de animación](animation-timeline.md). **Espacio** alterna
reproducir/pausar la animación y no es un atajo de menú — solo funciona con un
documento de más de un fotograma abierto. **Esc** cancela y **Enter** confirma
la acción en curso que esté activa (casi siempre un movimiento de selección
flotante) — consulta
[Selección y movimiento/copia flotante](selection-and-transform.md) para ver
exactamente qué cubre.

## Adónde ir a continuación

- Dibuja en el [lienzo](canvas-and-view.md) y elige colores desde el
  [centro de color](colour-hub.md).
- Organiza tu arte con [capas](layers.md) y [modos de fusión](blend-modes.md).
- [Selecciona y mueve](selection-and-transform.md) regiones de tu obra.
- Anima con la [línea de tiempo](animation-timeline.md), construye niveles con el
  [editor de tileset y mapa de tiles](tileset-and-tilemap.md), y envía recursos a
  través de la [exportación](export-and-pipeline.md).
- Acelera el trabajo repetitivo con
  [automatización y scripting](automation-and-scripting.md), dibuja con más precisión
  con las [ayudas visuales](visual-aids.md), y prueba las herramientas de
  [nube](cloud-and-collaboration.md) y [colaboración](collaboration.md) dentro de la sesión
  (en esta versión se ejecutan en memoria dentro de una sola ventana de la aplicación y no
  te conectan con otras ventanas ni con otras personas).
