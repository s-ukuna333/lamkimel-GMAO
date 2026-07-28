from flask import Blueprint, render_template, redirect, url_for, flash, request, send_file
from flask_login import login_required, current_user
from app import db
from app.models import Intervention, Equipement, Panne, PieceRechange, Fournisseur, User
from app.forms import RapportForm
from datetime import datetime
import io
import csv

rapports_bp = Blueprint('rapports', __name__, url_prefix='/rapports')

@rapports_bp.route('/', methods=['GET', 'POST'])
@login_required
def index():
    form = RapportForm()
    if form.validate_on_submit():
        type_rapport = form.type_rapport.data
        date_debut = form.date_debut.data
        date_fin = form.date_fin.data
        fmt = form.format.data
        return generer_rapport(type_rapport, date_debut, date_fin, fmt)
    return render_template('rapports/index.html', form=form)

def get_rapport_data(type_rapport, date_debut, date_fin):
    if type_rapport == 'interventions':
        data = Intervention.query.options(
            db.joinedload(Intervention.equipement),
            db.joinedload(Intervention.technicien_user)
        ).filter(
            Intervention.date_creation >= date_debut,
            Intervention.date_creation <= date_fin
        ).order_by(Intervention.date_creation).all()
        headers = ['ID', 'Titre', 'Equipement', 'Technicien', 'Type', 'Statut', 'Priorite', 'Date', 'Duree (h)', 'Cout (€)']
        rows = []
        for i in data:
            eq = i.equipement
            tech = i.technicien_user
            rows.append([i.id, i.titre, eq.nom if eq else '', tech.nom if tech else '',
                        i.type, i.statut, i.priorite,
                        i.date_creation.strftime('%d/%m/%Y') if i.date_creation else '',
                        i.duree or 0, i.cout_total])
        return headers, rows
    elif type_rapport == 'equipements':
        data = Equipement.query.filter_by(actif=True).all()
        headers = ['ID', 'Nom', 'Code', 'Type', 'Statut', 'Localisation', 'MTBF (h)', 'MTTR (h)', 'Disponibilite (%)']
        rows = [[e.id, e.nom, e.code, e.type or '', e.statut, e.localisation or '',
                e.mtbf(), e.mttr(), e.disponibilite()] for e in data]
        return headers, rows
    elif type_rapport == 'pannes':
        data = Panne.query.options(db.joinedload(Panne.equipement)).filter(
            Panne.date_signalement >= date_debut,
            Panne.date_signalement <= date_fin
        ).all()
        headers = ['ID', 'Equipement', 'Description', 'Gravite', 'Statut', 'Signalement', 'Resolution']
        rows = []
        for p in data:
            rows.append([p.id, p.equipement.nom if p.equipement else '', p.description[:60],
                        p.gravite, p.statut,
                        p.date_signalement.strftime('%d/%m/%Y') if p.date_signalement else '',
                        p.date_resolution.strftime('%d/%m/%Y') if p.date_resolution else ''])
        return headers, rows
    elif type_rapport == 'pieces':
        data = PieceRechange.query.filter_by(actif=True).order_by(PieceRechange.nom).all()
        headers = ['ID', 'Nom', 'Reference', 'Stock', 'Seuil', 'Prix (€)', 'Valeur stock (€)', 'Fournisseur']
        rows = []
        for p in data:
            f = Fournisseur.query.get(p.fournisseur_id) if p.fournisseur_id else None
            rows.append([p.id, p.nom, p.reference, p.quantite_stock, p.seuil_alerte,
                        p.prix_unitaire, p.valeur_stock(), f.nom if f else ''])
        return headers, rows
    elif type_rapport == 'cout':
        data = Intervention.query.options(db.joinedload(Intervention.equipement)).filter(
            Intervention.statut == 'termine',
            Intervention.date_fin >= date_debut,
            Intervention.date_fin <= date_fin
        ).all()
        headers = ['ID', 'Titre', 'Equipement', 'Main-d\'oeuvre (€)', 'Pieces (€)', 'Total (€)']
        rows = []
        for i in data:
            eq = i.equipement
            rows.append([i.id, i.titre, eq.nom if eq else '',
                        i.cout_main_oeuvre or 0, i.cout_pieces or 0, i.cout_total])
        return headers, rows
    elif type_rapport == 'mtbf_mttr':
        data = Equipement.query.filter_by(actif=True).all()
        headers = ['Equipement', 'Code', 'Nb Pannes', 'MTBF (h)', 'MTTR (h)', 'Disponibilite (%)']
        rows = [[e.nom, e.code, e.nb_pannes(), e.mtbf(), e.mttr(), e.disponibilite()] for e in data]
        return headers, rows
    elif type_rapport == 'techniciens':
        techniciens = User.query.filter_by(role='technicien', actif=True).all()
        headers = ['Technicien', 'Email', 'Interventions', 'Terminees', 'Duree moyenne (h)', 'Cout total (€)']
        rows = []
        for t in techniciens:
            interventions = Intervention.query.filter_by(technicien_id=t.id).all()
            terminees = [i for i in interventions if i.statut == 'termine']
            duree_moy = sum(i.duree or 0 for i in terminees) / max(len(terminees), 1)
            cout_total = sum(i.cout_total for i in interventions)
            rows.append([t.nom, t.email, len(interventions), len(terminees),
                        round(duree_moy, 2), round(cout_total, 2)])
        return headers, rows
    return [], []

def generer_rapport(type_rapport, date_debut, date_fin, fmt):
    headers, rows = get_rapport_data(type_rapport, date_debut, date_fin)
    if not headers:
        flash('Type de rapport inconnu', 'danger')
        return redirect(url_for('rapports.index'))

    if fmt == 'excel':
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = type_rapport
        ws.cell(row=1, column=1, value=f'Rapport: {type_rapport}').font = Font(bold=True, size=14)
        ws.cell(row=2, column=1, value=f'Periode: {date_debut} au {date_fin}')
        ws.cell(row=3, column=1, value=f'Genere le: {datetime.now().strftime("%d/%m/%Y %H:%M")}')
        header_fill = PatternFill(start_color='0D6EFD', end_color='0D6EFD', fill_type='solid')
        for col_idx, h in enumerate(headers, 1):
            cell = ws.cell(row=5, column=col_idx, value=h)
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center')
        for row_idx, row in enumerate(rows, 6):
            for col_idx, val in enumerate(row, 1):
                ws.cell(row=row_idx, column=col_idx, value=val)
        ws.column_dimensions['A'].width = 12
        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 3, 40)
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return send_file(output, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                        as_attachment=True, download_name=f'rapport_{type_rapport}.xlsx')
    else:
        from fpdf import FPDF
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font('Arial', 'B', 16)
        pdf.cell(0, 10, f'Rapport: {type_rapport}', ln=True, align='C')
        pdf.set_font('Arial', '', 10)
        pdf.cell(0, 8, f'Periode: {date_debut} au {date_fin}', ln=True, align='C')
        pdf.cell(0, 8, f'Genere le: {datetime.now().strftime("%d/%m/%Y %H:%M")}', ln=True, align='C')
        pdf.ln(5)
        col_count = len(headers)
        col_w = min(180 // max(col_count, 1), 50)
        pdf.set_font('Arial', 'B', 7)
        for h in headers:
            pdf.cell(col_w, 8, h[:col_w//3], border=1)
        pdf.ln()
        pdf.set_font('Arial', '', 6)
        for row in rows:
            for cell in row:
                pdf.cell(col_w, 5, str(cell)[:col_w//3], border=1)
            pdf.ln()
            if pdf.get_y() > 260:
                pdf.add_page()
        output = io.BytesIO()
        pdf.output(output)
        output.seek(0)
        return send_file(output, mimetype='application/pdf', as_attachment=True,
                        download_name=f'rapport_{type_rapport}.pdf')

@rapports_bp.route('/csv/<string:type_rapport>')
@login_required
def exporter_csv(type_rapport):
    data = Intervention.query.options(db.joinedload(Intervention.equipement)).order_by(
        Intervention.date_creation.desc()).limit(100).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Titre', 'Equipement', 'Type', 'Statut', 'Priorite', 'Date', 'Cout'])
    for i in data:
        writer.writerow([i.id, i.titre, i.equipement.nom if i.equipement else '',
                        i.type, i.statut, i.priorite,
                        i.date_creation.strftime('%d/%m/%Y') if i.date_creation else '',
                        i.cout_total])
    output.seek(0)
    return send_file(io.BytesIO(output.getvalue().encode('utf-8-sig')),
                    mimetype='text/csv', as_attachment=True, download_name='export_interventions.csv')
