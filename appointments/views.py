
from django.shortcuts import render, redirect, get_object_or_404
from django.core.cache import cache

from .models import Patient
from .forms import PatientForm


def index(request):

    # Delete patient
    if request.method == 'POST' and request.POST.get('action') == 'delete':

        patient_id = request.POST.get('patient_id')

        patient = get_object_or_404(Patient, id=patient_id)

        patient.delete()

        # Clear patient cache
        cache.delete('patient_list')

        return redirect('/')

    # Edit patient
    editing = request.GET.get('edit')
    patient = None

    if editing:
        patient = get_object_or_404(Patient, id=editing)

    # Save or update patient
    if request.method == 'POST' and request.POST.get('action') == 'save':

        if request.POST.get('patient_id'):
            patient = get_object_or_404(
                Patient,
                id=request.POST.get('patient_id')
            )

        form = PatientForm(request.POST, instance=patient)

        if form.is_valid():

            form.save()

            # Clear patient cache
            cache.delete('patient_list')

            return redirect('/')

    else:
        form = PatientForm(instance=patient)

    # Check Redis cache first
    patients = cache.get('patient_list')

    if patients is None:

        # Cache miss: Fetch records from Supabase
        patients = list(
            Patient.objects.values(
                'id',
                'name',
                'email',
                'phone',
                'age'
            ).order_by('-id')
        )

      
        cache.set('patient_list', patients, timeout=300)

    return render(
        request,
        'appointments/index.html',
        {
            'form': form,
            'patients': patients,
            'editing': editing
        }
    )
