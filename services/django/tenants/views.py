"""
API Views for Tenant Management
"""

from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.shortcuts import get_object_or_404
from .models import Tenant, PharmacyStaff
from .serializers import TenantSerializer, PharmacyStaffSerializer


class TenantListCreateView(generics.ListCreateAPIView):
    """List all tenants or create new tenant"""
    queryset = Tenant.objects.all()
    serializer_class = TenantSerializer
    permission_classes = [IsAdminUser]


class TenantDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update or delete a tenant"""
    queryset = Tenant.objects.all()
    serializer_class = TenantSerializer
    permission_classes = [IsAdminUser]


class TenantLicenseVerifyView(APIView):
    """Verify pharmacy license"""
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        tenant = get_object_or_404(Tenant, pk=pk)
        # TODO: Integrate with EMA API for license verification
        tenant.license_verified = True
        tenant.save()
        return Response({'message': 'License verified successfully'})


class TenantActivateView(APIView):
    """Activate tenant"""
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        tenant = get_object_or_404(Tenant, pk=pk)
        tenant.activate()
        return Response({'message': 'Tenant activated successfully'})


class TenantSuspendView(APIView):
    """Suspend tenant"""
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        tenant = get_object_or_404(Tenant, pk=pk)
        reason = request.data.get('reason', 'Suspended by administrator')
        tenant.suspend(reason=reason)
        return Response({'message': 'Tenant suspended successfully'})


class PharmacyStaffListView(generics.ListCreateAPIView):
    """List or create pharmacy staff members"""
    serializer_class = PharmacyStaffSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        tenant_id = self.kwargs['tenant_id']
        return PharmacyStaff.objects.filter(tenant_id=tenant_id)


class PharmacyStaffDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update or delete pharmacy staff member"""
    serializer_class = PharmacyStaffSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        tenant_id = self.kwargs['tenant_id']
        return PharmacyStaff.objects.filter(tenant_id=tenant_id)
