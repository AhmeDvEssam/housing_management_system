import json
from django.views.generic import TemplateView
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Count, Sum, Avg, Q
from django.db.models.functions import TruncMonth, TruncYear
from collections import defaultdict
from bookings.models import Booking, PersonTypeChoices, BookingType
from inventory.models import Club, Unit, Period, PricingRule

class AnalyticsDashboardView(TemplateView):
    template_name = "admin/analytics_dashboard.html"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['clubs'] = Club.objects.all()
        classifications = list(filter(None, Unit.objects.values_list('classification', flat=True).distinct()))
        context['classifications'] = classifications
        context['person_types'] = PersonTypeChoices.choices
        context['booking_types'] = BookingType.choices
        context['periods'] = Period.objects.all().order_by('start_date')
        
        years_start = [d.year for d in Booking.objects.dates('start_date', 'year')]
        years_record = [d.year for d in Booking.objects.filter(record_date__isnull=False).dates('record_date', 'year')]
        context['years'] = sorted(list(set(years_start + years_record)), reverse=True)
        return context

class AnalyticsDataApiView(APIView):
    def get(self, request, *args, **kwargs):
        qs = Booking.objects.exclude(status='ملغي')
        
        date_type = request.query_params.get('date_type', 'record_date')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        year = request.query_params.get('year')
        club_id = request.query_params.get('club_id')
        classification_id = request.query_params.get('classification_id')
        unit_id = request.query_params.get('unit_id')
        person_type = request.query_params.get('person_type')
        booking_type = request.query_params.get('booking_type')
        period_id = request.query_params.get('period_id')
        month = request.query_params.get('month')
        status_param = request.query_params.get('status', 'confirmed')
        pay_method_param = request.query_params.get('pay_method', 'all')
        
        # Apply date filters according to date_type
        if date_type == 'record_date':
            if start_date:
                qs = qs.filter(record_date__date__gte=start_date)
            if end_date:
                qs = qs.filter(record_date__date__lte=end_date)
            if year and year != 'all':
                qs = qs.filter(record_date__year=year)
            if month and month != 'all':
                qs = qs.filter(record_date__month=month)
        else:
            if start_date:
                qs = qs.filter(start_date__gte=start_date)
            if end_date:
                qs = qs.filter(start_date__lte=end_date)
            if year and year != 'all':
                qs = qs.filter(start_date__year=year)
            if month and month != 'all':
                qs = qs.filter(start_date__month=month)

        if club_id and club_id != 'all':
            qs = qs.filter(unit__floor__building__club_id=club_id)
        if classification_id and classification_id != 'all':
            qs = qs.filter(unit__classification=classification_id)
        if unit_id and unit_id != 'all':
            qs = qs.filter(unit_id=unit_id)
        if person_type and person_type != 'all':
            qs = qs.filter(person_type=person_type)
        if booking_type and booking_type != 'all':
            qs = qs.filter(booking_type=booking_type)
        if period_id and period_id != 'all':
            qs = qs.filter(period_id=period_id)

        # Slicer: Booking status (Paid / Confirmed vs Unpaid / Unconfirmed)
        if status_param == 'confirmed':
            qs = qs.filter(status__in=['مؤكد', 'مكتمل'])
        elif status_param == 'unconfirmed':
            qs = qs.filter(status='غير مؤكد')

        # Filter: Payment Method (Visa = 1, Bank = 2, Cash = 0)
        if pay_method_param and pay_method_param != 'all':
            try:
                pm_val = int(pay_method_param)
                if pm_val == 0:
                    qs = qs.filter(pay_method__in=[0, None])
                else:
                    qs = qs.filter(pay_method=pm_val)
            except ValueError:
                pass

        total_bookings = qs.count()
        total_revenue = qs.aggregate(sum=Sum('total_price'))['sum'] or 0
        total_paid_revenue = float(total_revenue)

        tree_data = list(qs.values('booking_type', 'status', 'person_type', 'army_region', 'pay_method', 'guest_id_no', 'guest_name', 'unit__allocation')
                           .annotate(count=Count('id'), rev=Sum('total_price')))

        # Helper to initialize nodes
        def node(): return {'c': 0, 'r': 0}

        tree = {
            'global_pt': {'civ': {'c':0,'r':0}, 'mil': {'c':0,'r':0}, 'fam': {'c':0,'r':0}, 'mar': {'c':0,'r':0}, 'vet': {'c':0,'r':0}},
            'total_bookings': total_bookings,
            'total_revenue': float(total_revenue),
            'total_paid_revenue': float(total_paid_revenue),
            'payments': {'visa': node(), 'bank': node(), 'cash': node(), 'unpaid': node()},
            'standard': {'t': node(), 'civ': node(), 'mil': node(), 'fam': node(), 'mar': node(), 'vet': node()},
            'armies': {'t': node(), 'list': {}},
            'lottery': {
                't': node(),
                'confirmed': {'t': node(), 'mil': node(), 'fam': node()},
                'unconfirmed': {'t': node(), 'mil': node(), 'fam': node()},
            },
            'allocations': {'t': node(), 'admin': node(), 'commander': node(), 'corporate': node(), 'permanent': node()},
            'global_pt': {'civ': node(), 'mil': node(), 'fam': node(), 'mar': node(), 'vet': node()}
        }

        for item in tree_data:
            bt = item['booking_type']
            pt = item['person_type']
            st = item['status']
            ar = item['army_region']
            pm = int(item.get('pay_method') or 0)
            gid = item.get('guest_id_no') or ''
            
            c = item['count']
            r = float(item['rev'] or 0)

            # 1. Global Person Types
            if pt in ['CIVILIAN_GENERAL', 'CIVILIAN_AF']: 
                tree['global_pt']['civ']['c'] += c
                tree['global_pt']['civ']['r'] += r
            elif pt in ['MILITARY', 'ACTIVE_MEMBER']: 
                tree['global_pt']['mil']['c'] += c
                tree['global_pt']['mil']['r'] += r
            elif pt == 'FAMILY_MEMBER': 
                tree['global_pt']['fam']['c'] += c
                tree['global_pt']['fam']['r'] += r
            elif pt == 'MARTYR': 
                tree['global_pt']['mar']['c'] += c
                tree['global_pt']['mar']['r'] += r
            elif pt == 'VETERAN': 
                tree['global_pt']['vet']['c'] += c
                tree['global_pt']['vet']['r'] += r

            # 2. Payments (Guaranteed 100% mathematical match with total_bookings!)
            if pm == 1:
                tree['payments']['visa']['c'] += c
                tree['payments']['visa']['r'] += r
            elif pm == 2:
                tree['payments']['bank']['c'] += c
                tree['payments']['bank']['r'] += r
            else:
                tree['payments']['cash']['c'] += c
                tree['payments']['cash']['r'] += r
                tree['payments']['unpaid']['c'] += c
                tree['payments']['unpaid']['r'] += r

            # 3. Booking Types
            if bt == BookingType.STANDARD:
                tree['standard']['t']['c'] += c
                tree['standard']['t']['r'] += r
                
                if pt in ['CIVILIAN_GENERAL', 'CIVILIAN_AF']: 
                    tree['standard']['civ']['c'] += c
                    tree['standard']['civ']['r'] += r
                elif pt in ['MILITARY', 'ACTIVE_MEMBER']: 
                    tree['standard']['mil']['c'] += c
                    tree['standard']['mil']['r'] += r
                elif pt == 'FAMILY_MEMBER': 
                    tree['standard']['fam']['c'] += c
                    tree['standard']['fam']['r'] += r
                elif pt == 'MARTYR': 
                    tree['standard']['mar']['c'] += c
                    tree['standard']['mar']['r'] += r
                elif pt == 'VETERAN': 
                    tree['standard']['vet']['c'] += c
                    tree['standard']['vet']['r'] += r

            elif bt == BookingType.ARMIES_REGIONS:
                tree['armies']['t']['c'] += c
                tree['armies']['t']['r'] += r
                if ar:
                    if ar not in tree['armies']['list']:
                        tree['armies']['list'][ar] = node()
                    tree['armies']['list'][ar]['c'] += c
                    tree['armies']['list'][ar]['r'] += r

            elif bt == BookingType.LOTTERY:
                tree['lottery']['t']['c'] += c
                tree['lottery']['t']['r'] += r
                
                is_conf = st in ['مؤكد', 'مكتمل']
                sub = 'confirmed' if is_conf else 'unconfirmed'
                tree['lottery'][sub]['t']['c'] += c
                tree['lottery'][sub]['t']['r'] += r
                
                if pt == 'MILITARY': 
                    tree['lottery'][sub]['mil']['c'] += c
                    tree['lottery'][sub]['mil']['r'] += r
                elif pt == 'FAMILY_MEMBER': 
                    tree['lottery'][sub]['fam']['c'] += c
                    tree['lottery'][sub]['fam']['r'] += r
                
            elif bt == BookingType.ALLOCATIONS:
                alloc_type = item.get('unit__allocation') or ''
                is_occupied = bool(gid) and gid != ''
                if not is_occupied:
                    tree['allocations']['t']['c'] += c
                    tree['allocations']['t']['r'] += r
                    
                    if alloc_type == 'ADMINISTRATIVE':
                        tree['allocations']['admin']['c'] += c
                        tree['allocations']['admin']['r'] += r
                    elif alloc_type == 'COMMANDER':
                        tree['allocations']['commander']['c'] += c
                        tree['allocations']['commander']['r'] += r
                    elif alloc_type == 'COMPANY':
                        tree['allocations']['corporate']['c'] += c
                        tree['allocations']['corporate']['r'] += r
                    elif alloc_type == 'PERMANENT':
                        tree['allocations']['permanent']['c'] += c
                        tree['allocations']['permanent']['r'] += r

        # Chart Data
        club_rev = list(qs.values('unit__floor__building__club__name')
                          .annotate(rev=Sum('total_price'), count=Count('id'))
                          .order_by('-rev'))
        
        trend_field = 'record_date' if date_type == 'record_date' else 'start_date'
        trend = list(qs.filter(**{f"{trend_field}__isnull": False})
                       .annotate(month=TruncMonth(trend_field))
                       .values('month')
                       .annotate(rev=Sum('total_price'), count=Count('id'))
                       .order_by('month'))

        # Multi-year comparison respecting filters
        qs_yearly = Booking.objects.exclude(status='ملغي')
        if status_param == 'confirmed':
            qs_yearly = qs_yearly.filter(status__in=['مؤكد', 'مكتمل'])
        elif status_param == 'unconfirmed':
            qs_yearly = qs_yearly.filter(status='غير مؤكد')

        if pay_method_param and pay_method_param != 'all':
            try:
                pm_val = int(pay_method_param)
                if pm_val == 0:
                    qs_yearly = qs_yearly.filter(pay_method__in=[0, None])
                else:
                    qs_yearly = qs_yearly.filter(pay_method=pm_val)
            except ValueError:
                pass

        if club_id and club_id != 'all':
            qs_yearly = qs_yearly.filter(unit__floor__building__club_id=club_id)
        if classification_id and classification_id != 'all':
            qs_yearly = qs_yearly.filter(unit__classification=classification_id)
        if person_type and person_type != 'all':
            qs_yearly = qs_yearly.filter(person_type=person_type)
        if booking_type and booking_type != 'all':
            qs_yearly = qs_yearly.filter(booking_type=booking_type)

        trend_year_raw = list(qs_yearly.filter(**{f"{trend_field}__isnull": False})
                                .annotate(year_date=TruncYear(trend_field))
                                .values('year_date')
                                .annotate(rev=Sum('total_price'), count=Count('id'))
                                .order_by('year_date'))
        
        trend_year = []
        for r in trend_year_raw:
            if r.get('year_date'):
                trend_year.append({
                    'year': r['year_date'].year,
                    'rev': float(r['rev'] or 0),
                    'count': r['count']
                })

        # Decomposition Tree Hierarchical Breakdown: Club -> Building -> Classification -> Floor -> Unit
        # Cache pricing rules for quick unit-level price matching
        rules_by_club = defaultdict(list)
        for r in PricingRule.objects.prefetch_related('units', 'buildings').all():
            for c in r.clubs.all():
                rules_by_club[c.id].append(r)

        booking_stats = {
            r['unit_id']: {'count': r['count'], 'rev': float(r['rev'] or 0)}
            for r in qs.values('unit_id').annotate(count=Count('id'), rev=Sum('total_price'))
        }

        all_units = Unit.objects.select_related('floor__building__club').all()
        decomp_data = []
        for u in all_units:
            club_id = u.floor.building.club_id
            bldg_id = u.floor.building_id
            rules = rules_by_club[club_id]
            
            prices = {'military': 0.0, 'family': 0.0, 'civilian_af': 0.0, 'civilian': 0.0}
            for pt in ['military', 'family', 'civilian_af', 'civilian']:
                best_r = None
                best_score = -1
                for r in rules:
                    price_val = getattr(r, f'price_{pt}', 0) or 0
                    if price_val <= 0: continue
                    if r.classifications:
                        allowed_cls = [c.strip() for c in r.classifications.split(',') if c.strip()]
                        if allowed_cls and u.classification not in allowed_cls: continue
                    if r.unit_types:
                        allowed_types = [t.strip() for t in r.unit_types.split(',') if t.strip()]
                        if allowed_types and u.unit_type not in allowed_types: continue
                    
                    score = 0
                    if any(unit.id == u.id for unit in r.units.all()): score += 1000
                    if any(b.id == bldg_id for b in r.buildings.all()): score += 100
                    if r.classifications: score += 50
                    if r.unit_types: score += 50
                    if score > best_score:
                        best_score = score
                        best_r = r
                if best_r:
                    prices[pt] = float(getattr(best_r, f'price_{pt}', 0) or 0)
            
            stats = booking_stats.get(u.id, {'count': 0, 'rev': 0.0})
            decomp_data.append({
                'club': u.floor.building.club.name or 'غير محدد',
                'building': u.floor.building.name or 'غير محدد',
                'classification': u.classification or 'غير مصنف',
                'floor': u.floor.label or 'غير محدد',
                'unit_id': u.id,
                'unit_no': u.unit_no or str(u.id),
                'count': stats['count'],
                'rev': stats['rev'],
                'prices': prices
            })

        # Top Units by Revenue and Bookings
        top_units = list(qs.values(
            'unit__unit_no',
            'unit__floor__building__club__name',
            'unit__floor__building__name',
            'unit__classification',
        ).annotate(
            rev=Sum('total_price'),
            count=Count('id'),
            avg_price=Avg('total_price')
        ).order_by('-rev')[:15])

        top_units_formatted = []
        for u in top_units:
            top_units_formatted.append({
                'unit_no': u['unit__unit_no'],
                'club': u['unit__floor__building__club__name'],
                'building': u['unit__floor__building__name'],
                'classification': u['unit__classification'],
                'rev': float(u['rev'] or 0),
                'count': u['count'],
                'avg_price': float(round(u['avg_price'] or 0, 2))
            })

        return Response({
            'tree': tree,
            'charts': {
                'club_distribution': club_rev,
                'trend': trend,
                'trend_year': trend_year,
                'decomp_data': decomp_data,
                'top_units': top_units_formatted
            }
        })
