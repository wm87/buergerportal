from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.db.models.functions import ExtractYear
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.utils.formats import date_format
from django.utils import timezone

from .forms import (AntragForm, KommentarForm, EntscheidungForm,
                    WorkflowSchrittForm, AntragStatusForm)
from .models import (Antrag, WorkflowSchritt, Abstimmung,
                     Entscheidung, Benachrichtigung, erstelle_workflow)


# ─── Public ───────────────────────────────────────────────────────────────────

def home(request):
    neueste = Antrag.objects.filter(oeffentlich=True).annotate(
        kommentar_count=Count('kommentare', distinct=True),
        stimmen_count=Count('abstimmungen', distinct=True),
    ).order_by('-erstellt_am')[:6]
    stats = {
        'gesamt': Antrag.objects.filter(oeffentlich=True).count(),
        'in_bearbeitung': Antrag.objects.filter(status='in_bearbeitung').count(),
        'abgeschlossen': Antrag.objects.filter(status='abgeschlossen').count(),
        'abstimmung': Antrag.objects.filter(status='beteiligung').count(),
    }
    homepage_data = {
        'stats': stats,
        'requests': [
            {
                'id': antrag.pk,
                'title': antrag.titel,
                'description': antrag.beschreibung,
                'category': antrag.kategorie,
                'categoryLabel': antrag.get_kategorie_display(),
                'statusLabel': antrag.get_status_display(),
                'statusClass': antrag.get_status_css(),
                'location': antrag.standort,
                'commentCount': antrag.kommentar_count,
                'votingActive': antrag.abstimmung_aktiv,
                'voteCount': antrag.stimmen_count,
                'createdAt': date_format(antrag.erstellt_am, 'd.m.Y'),
                'imageUrl': antrag.bild.url if antrag.bild else None,
                'detailPath': reverse('portal:antrag_detail', args=[antrag.pk]),
            }
            for antrag in neueste
        ],
        'authenticated': request.user.is_authenticated,
        'links': {
            'createRequest': reverse('portal:antrag_erstellen'),
            'requestList': reverse('portal:antraege_liste'),
            'registerCitizen': reverse('register_buerger'),
            'registerOfficial': reverse('register_amtstraeger'),
        },
    }
    return render(request, 'home.html', {'homepage_data': homepage_data})


def antraege_liste(request):
    antraege = Antrag.objects.filter(oeffentlich=True).annotate(
        kommentar_count=Count('kommentare'),
        stimmen_count=Count('abstimmungen')
    )
    suche = request.GET.get('q', '')
    kategorie = request.GET.get('kat', '')
    status = request.GET.get('status', '')

    if suche:
        antraege = antraege.filter(
            Q(titel__icontains=suche) | Q(beschreibung__icontains=suche) |
            Q(standort__icontains=suche) | Q(aktenzeichen__icontains=suche)
        )
    if kategorie:
        antraege = antraege.filter(kategorie=kategorie)
    if status:
        antraege = antraege.filter(status=status)

    antraege = antraege.order_by('-erstellt_am')
    paginator = Paginator(antraege, 12)
    page = paginator.get_page(request.GET.get('page'))

    return render(request, 'portal/antraege_liste.html', {
        'antraege': page, 'suche': suche, 'kategorie': kategorie, 'status_filter': status,
        'kategorie_choices': Antrag.KATEGORIE_CHOICES,
        'status_choices': Antrag.STATUS_CHOICES,
    })


def antrag_detail(request, pk):
    antrag = get_object_or_404(Antrag, pk=pk)
    if not antrag.oeffentlich and (
            not request.user.is_authenticated or
            (request.user != antrag.ersteller and not request.user.ist_amtstraeger)
    ):
        messages.error(request, 'Dieser Antrag ist nicht öffentlich.')
        return redirect('portal:antraege_liste')

    kommentare = antrag.kommentare.filter(oeffentlich=True)
    workflow_schritte = antrag.workflow_schritte.all()
    user_stimme = None
    kommentar_form = KommentarForm()

    if request.user.is_authenticated:
        try:
            user_stimme = antrag.abstimmungen.get(buerger=request.user).stimme
        except Abstimmung.DoesNotExist:
            pass

    if request.method == 'POST':
        if not request.user.is_authenticated:
            return redirect('login')
        aktion = request.POST.get('aktion')

        if aktion == 'kommentar':
            kommentar_form = KommentarForm(request.POST)
            if kommentar_form.is_valid():
                k = kommentar_form.save(commit=False)
                k.antrag = antrag
                k.autor = request.user
                k.ist_behoerden_kommentar = request.user.ist_amtstraeger
                k.save()
                _notify(antrag, 'kommentar', f'Neuer Kommentar zu Antrag {antrag.aktenzeichen}')
                messages.success(request, 'Kommentar hinzugefügt.')
                return redirect('portal:antrag_detail', pk=pk)

        elif aktion == 'abstimmen':
            stimme = request.POST.get('stimme')
            if stimme in ['dafuer', 'dagegen', 'enthalten']:
                Abstimmung.objects.update_or_create(
                    antrag=antrag, buerger=request.user, defaults={'stimme': stimme}
                )
                messages.success(request, 'Stimme gezählt.')
                return redirect('portal:antrag_detail', pk=pk)

        elif aktion == 'schritt_abschliessen' and request.user.ist_amtstraeger:
            schritt_id = request.POST.get('schritt_id')
            schritt = get_object_or_404(WorkflowSchritt, pk=schritt_id, antrag=antrag)
            form = WorkflowSchrittForm(request.POST, instance=schritt)
            if form.is_valid():
                s = form.save(commit=False)
                s.status = 'abgeschlossen'
                s.abgeschlossen_am = timezone.now()
                s.save()
                # Activate next step
                naechster = antrag.workflow_schritte.filter(schritt_nr=schritt.schritt_nr + 1).first()
                if naechster:
                    naechster.status = 'aktiv'
                    naechster.save()
                    _update_antrag_status(antrag, naechster.schritt_nr)
                else:
                    antrag.status = 'abgeschlossen'
                    antrag.save()
                _notify(antrag, 'status', f'Schritt {schritt.schritt_nr} abgeschlossen: {schritt.bezeichnung}')
                messages.success(request, f'Schritt {schritt.schritt_nr} erfolgreich abgeschlossen.')
                return redirect('portal:antrag_detail', pk=pk)

        elif aktion == 'entscheidung' and request.user.ist_amtstraeger:
            form = EntscheidungForm(request.POST)
            if form.is_valid():
                e = form.save(commit=False)
                e.antrag = antrag
                e.amtstraeger = request.user
                e.save()
                antrag.status = 'entschieden'
                antrag.save()
                _notify(antrag, 'entscheidung',
                        f'Entscheidung zu Antrag {antrag.aktenzeichen}: {e.get_ergebnis_display()}')
                messages.success(request, 'Entscheidung gespeichert.')
                return redirect('portal:antrag_detail', pk=pk)

        elif aktion == 'status_update' and request.user.ist_amtstraeger:
            form = AntragStatusForm(request.POST, instance=antrag)
            if form.is_valid():
                form.save()
                messages.success(request, 'Status aktualisiert.')
                return redirect('portal:antrag_detail', pk=pk)

    ctx = {
        'antrag': antrag,
        'kommentare': kommentare,
        'workflow_schritte': workflow_schritte,
        'kommentar_form': kommentar_form,
        'user_stimme': user_stimme,
        'entscheidung_form': EntscheidungForm() if request.user.is_authenticated and request.user.ist_amtstraeger and not hasattr(
            antrag, 'entscheidung') else None,
        'status_form': AntragStatusForm(
            instance=antrag) if request.user.is_authenticated and request.user.ist_amtstraeger else None,
        'schritt_form': WorkflowSchrittForm(),
    }
    return render(request, 'portal/antrag_detail.html', ctx)


# ─── Authenticated ────────────────────────────────────────────────────────────

@login_required
def dashboard(request):
    user = request.user
    if user.ist_amtstraeger:
        return redirect('portal:behoerden_dashboard')

    meine_antraege = Antrag.objects.filter(ersteller=user).order_by('-erstellt_am')[:8]
    abstimmungen = Antrag.objects.filter(abstimmung_aktiv=True, oeffentlich=True
                                         ).annotate(sc=Count('abstimmungen')).order_by('-sc')[:5]
    notifs = user.benachrichtigungen.filter(gelesen=False)[:8]
    stats = {
        'total': Antrag.objects.filter(ersteller=user).count(),
        'in_bearbeitung': Antrag.objects.filter(ersteller=user, status='in_bearbeitung').count(),
        'abgeschlossen': Antrag.objects.filter(ersteller=user, status='abgeschlossen').count(),
        'ungelesen': notifs.count(),
    }
    return render(request, 'portal/dashboard.html', {
        'meine_antraege': meine_antraege,
        'abstimmungen': abstimmungen,
        'notifs': notifs,
        'stats': stats,
    })


@login_required
def behoerden_dashboard(request):
    if not request.user.ist_amtstraeger:
        return redirect('portal:dashboard')

    antraege = Antrag.objects.all().annotate(
        kcount=Count('kommentare'),
        scount=Count('abstimmungen')
    )
    status_f = request.GET.get('status', '')
    kat_f = request.GET.get('kat', '')
    prio_f = request.GET.get('prio', '')
    assigned_f = request.GET.get('assigned', '')
    q = request.GET.get('q', '')

    if status_f:    antraege = antraege.filter(status=status_f)
    if kat_f:       antraege = antraege.filter(kategorie=kat_f)
    if prio_f:      antraege = antraege.filter(prioritaet=prio_f)
    if assigned_f == 'me': antraege = antraege.filter(zugewiesen_an=request.user)
    if q:           antraege = antraege.filter(Q(titel__icontains=q) | Q(aktenzeichen__icontains=q))

    antraege = antraege.order_by('-erstellt_am')

    today = timezone.localdate()
    # Überfällige Workflow-Schritte
    overdue = WorkflowSchritt.objects.filter(
        status='aktiv', deadline__lt=today
    ).select_related('antrag', 'bearbeiter').order_by('deadline')[:10]

    stats = {
        'gesamt': Antrag.objects.count(),
        'neu': Antrag.objects.filter(status='eingereicht').count(),
        'in_bearbeitung': Antrag.objects.filter(status='in_bearbeitung').count(),
        'entschieden': Antrag.objects.filter(status__in=['entschieden', 'abgeschlossen']).count(),
        'mir_zugewiesen': Antrag.objects.filter(zugewiesen_an=request.user).count(),
        'overdue': WorkflowSchritt.objects.filter(
            status='aktiv', deadline__lt=today
        ).count(),
    }

    paginator = Paginator(antraege, 20)
    page = paginator.get_page(request.GET.get('page'))

    return render(request, 'portal/behoerden_dashboard.html', {
        'antraege': page, 'stats': stats, 'overdue': overdue,
        'status_f': status_f, 'kat_f': kat_f, 'prio_f': prio_f, 'assigned_f': assigned_f, 'q': q,
        'status_choices': Antrag.STATUS_CHOICES,
        'kategorie_choices': Antrag.KATEGORIE_CHOICES,
        'prioritaet_choices': Antrag.PRIORITAET_CHOICES,
    })


@login_required
def antrag_erstellen(request):
    if request.method == 'POST':
        form = AntragForm(request.POST, request.FILES)
        if form.is_valid():
            antrag = form.save(commit=False)
            antrag.ersteller = request.user
            antrag.save()
            erstelle_workflow(antrag)
            messages.success(request, f'Antrag {antrag.aktenzeichen} erfolgreich eingereicht.')
            return redirect('portal:antrag_detail', pk=antrag.pk)
    else:
        form = AntragForm()
    return render(request, 'portal/antrag_erstellen.html', {'form': form})


def statistiken(request):
    """Render public statistics for the latest ten calendar years."""
    report_date = timezone.localdate()
    current_year = report_date.year
    years = list(range(current_year - 9, current_year + 1))
    public_antraege = Antrag.objects.filter(oeffentlich=True)

    annual_rows = (
        public_antraege.annotate(year=ExtractYear('erstellt_am'))
        .filter(year__range=(years[0], current_year))
        .values('year')
        .annotate(
            eingereicht=Count('pk'),
            abgeschlossen=Count('pk', filter=Q(status='abgeschlossen')),
            genehmigt=Count(
                'entscheidung__pk',
                filter=Q(entscheidung__ergebnis='genehmigt'),
            ),
            abgelehnt=Count(
                'entscheidung__pk',
                filter=Q(entscheidung__ergebnis='abgelehnt'),
            ),
        )
    )
    annual_by_year = {row['year']: row for row in annual_rows}

    jahres_daten = []
    previous_submissions = None
    for year in years:
        row = annual_by_year.get(year, {})
        submissions = row.get('eingereicht', 0)
        if year == current_year:
            trend = 'in_progress'
        elif previous_submissions is None:
            trend = 'unknown'
        elif submissions > previous_submissions:
            trend = 'up'
        elif submissions < previous_submissions:
            trend = 'down'
        else:
            trend = 'steady'
        jahres_daten.append({
            'year': year,
            'eingereicht': submissions,
            'abgeschlossen': row.get('abgeschlossen', 0),
            'genehmigt': row.get('genehmigt', 0),
            'abgelehnt': row.get('abgelehnt', 0),
            'trend': trend,
            'is_current_year': year == current_year,
        })
        previous_submissions = submissions

    category_counts = dict(
        public_antraege.values('kategorie')
        .annotate(count=Count('pk'))
        .values_list('kategorie', 'count')
    )
    kat_daten = [
        {'label': label, 'count': category_counts.get(code, 0)}
        for code, label in Antrag.KATEGORIE_CHOICES
    ]

    # Status and priority distributions are grouped in the database.
    counts_by_status = dict(
        public_antraege.values('status')
        .annotate(count=Count('pk'))
        .values_list('status', 'count')
    )
    status_daten = []
    for code, label in Antrag.STATUS_CHOICES:
        cnt = counts_by_status.get(code, 0)
        if cnt:
            status_daten.append({'label': label, 'count': cnt})

    prio_order = [('niedrig', 'Niedrig'), ('mittel', 'Mittel'), ('hoch', 'Hoch'), ('kritisch', 'Kritisch')]
    counts_by_priority = dict(
        public_antraege.values('prioritaet')
        .annotate(count=Count('pk'))
        .values_list('prioritaet', 'count')
    )
    prio_daten = [
        (label, counts_by_priority.get(code, 0))
        for code, label in prio_order
    ]

    request_totals = public_antraege.aggregate(
        total=Count('pk'),
        abgeschlossen=Count('pk', filter=Q(status='abgeschlossen')),
    )
    decision_totals = Entscheidung.objects.filter(antrag__oeffentlich=True).aggregate(
        total=Count('pk'),
        genehmigt=Count('pk', filter=Q(ergebnis='genehmigt')),
        abgelehnt=Count('pk', filter=Q(ergebnis='abgelehnt')),
    )
    total = request_totals['total']
    abgeschlossen = request_totals['abgeschlossen']
    genehmigt = decision_totals['genehmigt']
    abgelehnt = decision_totals['abgelehnt']
    decisions_total = genehmigt + abgelehnt

    ctx = {
        'chart_data': {
            'years': [row['year'] for row in jahres_daten],
            'eingereicht': [row['eingereicht'] for row in jahres_daten],
            'abgeschlossen': [row['abgeschlossen'] for row in jahres_daten],
            'genehmigt': [row['genehmigt'] for row in jahres_daten],
            'abgelehnt': [row['abgelehnt'] for row in jahres_daten],
            'kategorie_labels': [row['label'] for row in kat_daten],
            'kategorie_werte': [row['count'] for row in kat_daten],
            'status_labels': [row['label'] for row in status_daten],
            'status_werte': [row['count'] for row in status_daten],
            'prioritaet_labels': [label for label, _ in prio_daten],
            'prioritaet_werte': [count for _, count in prio_daten],
        },
        'jahres_daten': jahres_daten,
        'report_date': report_date,
        'report_year_start': years[0],
        'report_year_end': years[-1],
        'kpi': {
            'total': total,
            'abgeschlossen': abgeschlossen,
            'genehmigt': genehmigt,
            'abgelehnt': abgelehnt,
            'binary_decisions': decisions_total,
            'all_decisions': decision_totals['total'],
            'other_decisions': decision_totals['total'] - decisions_total,
            'quote': round(genehmigt / decisions_total * 100) if decisions_total else 0,
            'completion_rate': round(abgeschlossen / total * 100) if total else 0,
            'rejection_rate': round(abgelehnt / decisions_total * 100) if decisions_total else 0,
        }
    }
    return render(request, 'portal/statistiken.html', ctx)


@login_required
def notifs_gelesen(request):
    request.user.benachrichtigungen.filter(gelesen=False).update(gelesen=True)
    return JsonResponse({'ok': True})


@login_required
def notifs_count(request):
    return JsonResponse({'count': request.user.benachrichtigungen.filter(gelesen=False).count()})


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _notify(antrag, typ, text):
    Benachrichtigung.objects.create(empfaenger=antrag.ersteller, typ=typ, antrag=antrag, text=text)
    if antrag.zugewiesen_an and antrag.zugewiesen_an != antrag.ersteller:
        Benachrichtigung.objects.create(empfaenger=antrag.zugewiesen_an, typ=typ, antrag=antrag, text=text)


def _update_antrag_status(antrag, naechster_schritt_nr):
    mapping = {
        2: 'vorpruefung',
        3: 'in_bearbeitung',
        4: 'beteiligung',
        5: 'entscheidung',
        6: 'entscheidung',
        7: 'entschieden',
    }
    new_status = mapping.get(naechster_schritt_nr)
    if new_status:
        antrag.status = new_status
        antrag.save(update_fields=['status'])



