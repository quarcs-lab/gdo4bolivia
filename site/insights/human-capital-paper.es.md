---
title: Dónde se estanca el capital humano en Bolivia
subtitle: La desnutrición, las barreras lingüísticas y la desigualdad educativa se agrupan en el espacio y dibujan un mapa de siete u ocho regiones que ignora los límites departamentales.
---

## Resumen ejecutivo

Cinco obstáculos a la formación de capital humano (la desnutrición infantil, no hablar castellano, el abandono de la secundaria de varones y de mujeres, y la desigualdad en los años de educación) no se reparten al azar entre los 339 municipios de Bolivia: **se agrupan en el espacio**. Combinando el análisis de puntos calientes con un algoritmo que traza regiones a partir de los datos, el estudio encuentra un gran conglomerado de altas restricciones en el centro del país, otro de alto abandono escolar en el norte, y **ocho (o siete) “regiones analíticas” cuyos límites cruzan los departamentales**. La lección para la política pública: estos problemas exigen coordinación entre gobiernos locales, no soluciones departamento por departamento.

## Conceptos clave

### 1. 🧩 La pregunta

> 💡 **Idea central:** un municipio tiende a parecerse a sus vecinos. Si los problemas se agrupan, la política debe seguir a los conglomerados, no solo al mapa oficial.

El estudio pregunta dos cosas a la vez:

- 📊 **Similitud de atributos**: ¿qué municipios enfrentan restricciones parecidas?
- 📍 **Similitud de ubicación**: ¿esos municipios están uno al lado del otro?

Una región que cumple ambas es un **conglomerado espacial**.

### 2. 📚 Los datos: cinco restricciones

Las cinco provienen del Atlas Municipal de los ODS en Bolivia (SDSN Bolivia, 2020), para 339 municipios.

| Restricción | Qué mide | Año de la fuente | Promedio |
|---|---|---|---|
| 🍽️ Desnutrición crónica infantil | % de niños menores de 5 años | 2016 | 23.7 % |
| 🗣️ Población que no habla castellano | % de personas de 3 años o más sin el castellano como lengua materna, primera o segunda | 2012 | 15.1 % |
| 🎒 Abandono de la secundaria, varones | % de varones matriculados que abandonan | 2017 | 5.0 % |
| 🎒 Abandono de la secundaria, mujeres | % de mujeres matriculadas que abandonan | 2017 | 4.1 % |
| ⚖️ Desigualdad educativa | Gini de los años de escolaridad, de 25 a 65 años | 2012 | 0.39 |

**Primera mirada a los mapas:** la desnutrición, la población que no habla castellano y la desigualdad educativa se concentran en el **centro y el oeste**; el abandono escolar sigue otro patrón, más alto en el **noreste**.

### 3. 🛠️ El método en tres pasos

```
Cinco restricciones -> ACP (2 puntajes resumen) -> Moran local (puntos calientes y fríos) -> Max-p (regiones para todos los municipios)
```

| Paso | Herramienta | Su tarea, en simple |
|---|---|---|
| 1 | **Componentes principales (ACP)** | Condensar cinco variables en dos puntajes que conservan la mayor parte de la información |
| 2 | **I de Moran local (LISA)** | Encontrar **puntos calientes** (alto junto a alto) y **puntos fríos** (bajo junto a bajo) estadísticamente significativos |
| 3 | **Regionalización Max-p** | Agrupar *todos* los municipios en regiones contiguas y similares; el número de regiones lo deciden los datos |

**El paso 1 en cifras.** Los dos puntajes explican el **72 %** de la variación:

- **CP1 (45 %)**: el puntaje de “**privación**”: desnutrición, desigualdad educativa y población que no habla castellano.
- **CP2 (27 %)**: el puntaje de “**abandono**”: abandono de la secundaria de varones y de mujeres (con signo invertido: CP2 bajo = abandono alto).

**Ajustes del paso 2.** Son vecinos los municipios que comparten un límite o un vértice (contigüidad tipo reina); significancia al **p = 0.01**, más estricta que la habitual, para evitar falsas alarmas al evaluar muchos municipios.

**Ajustes del paso 3.** Cada región debe reunir al menos el **10 % de la población**; sus municipios deben ser contiguos; no se impone nada más.

### 4. 🔥 Lo que muestran los puntos calientes

**Privación (CP1).** Fuerte agrupamiento: **I de Moran global = 0.57**.

| | Municipios | Desnutrición | Gini educativo | No hablan castellano |
|---|---|---|---|---|
| 🔴 Puntos calientes (centro) | 32 | 37.5 % | 0.53 | 43.8 % |
| 🔵 Puntos fríos (dispersos) | 18 | 19.2 % | 0.33 | 5.2 % |

**Abandono (CP2).** También se agrupa (I de Moran = 0.39). Un gran **conglomerado de alto abandono en el norte**: 27 municipios donde abandona el 8.1 % de los varones y el 7.6 % de las mujeres. Un grupo de bajo abandono de 15 municipios: 4.9 % y 4.1 %.

> ⚠️ **Límite de los puntos calientes:** la mayoría de los municipios (284 de 339 en el CP1) resultan “no significativos”. El análisis de puntos calientes no dice nada sobre ellos.

### 5. 🗺️ Un nuevo mapa de Bolivia

Max-p llena ese vacío y clasifica a **todos** los municipios.

| | Mapa administrativo | Mapa analítico |
|---|---|---|
| Unidades | 9 departamentos | 8 regiones (CP1) o 7 regiones (CP2) |
| Origen | La historia y la política, en gran parte coloniales | Los datos: restricciones similares + contigüidad |
| Dentro de cada unidad | Solo comparten ubicación | Comparten ubicación **y** restricciones |

Hallazgos clave:

- 🧭 **Las regiones cruzan los límites departamentales.** Las restricciones desbordan las fronteras administrativas.
- 🧩 **Los departamentos son desiguales por dentro.** Cochabamba y La Paz abarcan cinco regiones analíticas cada uno; Pando y Beni solo dos.
- ✅ **Los dos métodos coinciden donde importa.** El punto caliente central de privación cae dentro de una sola región Max-p (la Región 4).

### 6. 🤝 ¿Puntos calientes o regiones? Ambos.

**P: ¿Cuál método es mejor?**
R: Ninguno por sí solo. Responden a preguntas distintas.

**P: ¿Por qué no usar solo Max-p?**
R: Clasifica a todos, pero no señala los núcleos extremos ni los casos atípicos.

**P: ¿Por qué no usar solo los puntos calientes?**
R: Encuentran los extremos, pero dejan el medio sin clasificar.

```
Paso 1: Moran local -> encontrar los núcleos extremos (puntos calientes y fríos)
Paso 2: Max-p -> ubicar a cada uno de los demás municipios en una región
Resultado: conglomerados robustos para la investigación y las prioridades de política
```

> 🎯 **Lección para la política pública:** cuando el subdesarrollo de un municipio refuerza el de sus vecinos, se forma una trampa espacial de pobreza. Salir de ella requiere que varios gobiernos locales actúen juntos.

## Conclusiones clave

- 📍 **Las restricciones al capital humano se agrupan.** Los municipios vecinos enfrentan obstáculos parecidos.
- 🔴 **El centro es el más afectado**: 32 municipios combinan alta desnutrición (37.5 %), escolaridad desigual (Gini 0.53) y una gran proporción de personas que no hablan castellano (43.8 %).
- 🎒 **El abandono escolar tiene su propia geografía**, concentrada en el norte.
- 🗺️ **Bolivia se divide en 7 u 8 regiones definidas por los datos**, cuyos límites ignoran los nueve departamentos.
- 🤝 **Use ambas herramientas en secuencia**: puntos calientes para los extremos, Max-p para todos los demás.

## Preguntas abiertas y próximos pasos

**Preguntas para reflexionar**

1. ❓ Si la región más afectada abarca varios departamentos, **¿quién debería liderar la respuesta** y cómo deberían repartirse los presupuestos?
2. ❓ ¿Estos conglomerados **persistieron o se disolvieron** entre ~2012 y ~2024?

**Próximos pasos**

- 🔁 **Actualice el análisis con los datos del observatorio.** El Atlas de los ODS 2026 tiene equivalentes cercanos de las cinco restricciones hacia 2012 y hacia 2024 para 343 municipios: la desnutrición crónica [`sdg2_2_dcn`](indicators/municipalities343-sdg02/), la población que no habla castellano [`sdg10_2_esp`](indicators/municipalities343-sdg10/), el abandono de la secundaria de mujeres y varones [`sdg4_1_asm` y `sdg4_1_ash`](indicators/municipalities343-sdg04/) y el Gini de los años de escolaridad [`sdg10_4_gin`](indicators/municipalities343-sdg10/). Las definiciones difieren de las del Atlas 2020: compare patrones, no niveles.
- 🧪 **Pruebe la robustez**, como sugieren los autores: otras definiciones de vecindad, otros umbrales de tamaño para Max-p u otro método de agrupamiento con restricción espacial.
