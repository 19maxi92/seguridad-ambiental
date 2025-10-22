from flask import Flask, render_template, request
from datetime import datetime, timedelta
import pandas as pd

app = Flask(__name__)

# Cargar datos
df = pd.read_csv('database/documentos.csv')

@app.route('/')
def index():
    ubicacion = request.args.get('ubicacion', 'Todos')
    tipo = request.args.get('tipo', 'Todos')
    search = request.args.get('search', '')

    df_filtered = df.copy()
    if ubicacion != 'Todos':
        df_filtered = df_filtered[df_filtered['Ubicacion'] == ubicacion]
    if tipo != 'Todos':
        df_filtered = df_filtered[df_filtered['Tipo'] == tipo]
    if search:
        df_filtered = df_filtered[df_filtered['Titulo'].str.contains(search, case=False)]

    return render_template('index.html', documentos=df_filtered.to_dict(orient='records'))


@app.route('/dashboard')
def dashboard():
    # Convertir la columna Fecha a datetime
    df['Fecha_dt'] = pd.to_datetime(df['Fecha'], dayfirst=True, errors='coerce')

    # Contar documentos por tipo y ubicación
    tipo_counts = df['Tipo'].value_counts().to_dict()
    ubicacion_counts = df['Ubicacion'].value_counts().to_dict()

    # Leer filtros desde la URL
    filtro_ubic = request.args.get('ubicacion', 'Todos')
    filtro_tipo = request.args.get('tipo', 'Todos')
    filtro_desde = request.args.get('desde', '')
    filtro_hasta = request.args.get('hasta', '')

    df_filtrado = df.copy()

    if filtro_ubic != 'Todos':
        df_filtrado = df_filtrado[df_filtrado['Ubicacion'] == filtro_ubic]
    if filtro_tipo != 'Todos':
        df_filtrado = df_filtrado[df_filtrado['Tipo'] == filtro_tipo]
    if filtro_desde:
        desde_dt = pd.to_datetime(filtro_desde)
        df_filtrado = df_filtrado[df_filtrado['Fecha_dt'] >= desde_dt]
    if filtro_hasta:
        hasta_dt = pd.to_datetime(filtro_hasta)
        df_filtrado = df_filtrado[df_filtrado['Fecha_dt'] <= hasta_dt]

    # Documentos próximos a revisión (en los próximos 30 días, después de filtros)
    hoy = datetime.today()
    proximos_30 = hoy + timedelta(days=30)
    proximos = df_filtrado[(df_filtrado['Fecha_dt'] >= hoy) & (df_filtrado['Fecha_dt'] <= proximos_30)]
    proximos_dict = proximos[['NumDoc','Titulo','Fecha','Ubicacion']].to_dict(orient='records')

    # Última fecha de actualización por planta
    ultimas = df_filtrado.groupby('Ubicacion')['Fecha_dt'].max().to_dict()
    ultimas_str = {k:v.strftime('%d/%m/%Y') for k,v in ultimas.items()}

    return render_template('dashboard.html', 
                           tipo_counts=tipo_counts, 
                           ubicacion_counts=ubicacion_counts,
                           proximos_dict=proximos_dict,
                           ultimas_str=ultimas_str)


@app.route('/dashboard')

# Nueva ruta: detalle de documento
@app.route('/detalle/<numdoc>')
def detalle(numdoc):
    doc = df[df['NumDoc'] == numdoc].to_dict(orient='records')
    if not doc:
        return "Documento no encontrado", 404

    doc = doc[0]
    # Elegir CSV según ubicación
    if doc['Ubicacion'] == 'LP':
        registros = pd.read_csv('database/residuos_lp.csv').to_dict(orient='records')
    else:
        registros = pd.read_csv('database/residuos_mdq.csv').to_dict(orient='records')

    return render_template('detalle.html', doc=doc, registros=registros)

if __name__ == '__main__':
    app.run(debug=True)
