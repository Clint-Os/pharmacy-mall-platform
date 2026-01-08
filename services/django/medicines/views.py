"""API Views for Medicine Catalog"""
from rest_framework import generics
from rest_framework.permissions import IsAdminUser
from .models import Medicine
from .serializers import MedicineSerializer


class MedicineListView(generics.ListCreateAPIView):
    """List all medicines or create new medicine"""
    queryset = Medicine.objects.filter(is_active=True)
    serializer_class = MedicineSerializer
    permission_classes = [IsAdminUser]


class MedicineDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update or delete a medicine"""
    queryset = Medicine.objects.all()
    serializer_class = MedicineSerializer
    permission_classes = [IsAdminUser]


class MedicineSearchView(generics.ListAPIView):
    """Search medicines by name, ATC code, or ingredients"""
    serializer_class = MedicineSerializer

    def get_queryset(self):
        query = self.request.query_params.get('q', '')
        return Medicine.objects.filter(
            is_active=True,
            name__icontains=query
        )[:50]
