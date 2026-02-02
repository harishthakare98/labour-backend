from rest_framework import viewsets, status, filters
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.utils import timezone
from django.db.models import Q
from .models import *
from .serializers import *


@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    serializer = RegisterSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response({
            'user': UserSerializer(user).data,
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    username = request.data.get('username')
    password = request.data.get('password')
    
    user = authenticate(username=username, password=password)
    if user:
        refresh = RefreshToken.for_user(user)
        return Response({
            'user': UserSerializer(user).data,
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        })
    return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def profile(request):
    serializer = UserSerializer(request.user)
    return Response(serializer.data)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_profile(request):
    serializer = UserSerializer(request.user, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class JobViewSet(viewsets.ModelViewSet):
    queryset = Job.objects.all().order_by('-created_at')
    serializer_class = JobSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter]
    search_fields = ['title', 'city', 'skills_required']
    
    def get_queryset(self):
        queryset = Job.objects.all()
        user = self.request.user
        
        if user.role == 'CONTRACTOR':
            queryset = queryset.filter(posted_by=user)
        elif user.role == 'LABOUR':
            queryset = queryset.filter(status='OPEN')
        
        city = self.request.query_params.get('city', None)
        skill = self.request.query_params.get('skill', None)
        
        if city:
            queryset = queryset.filter(city__icontains=city)
        if skill:
            queryset = queryset.filter(skills_required__icontains=skill)
            
        return queryset.order_by('-created_at')
    
    def perform_create(self, serializer):
        serializer.save(posted_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def apply(self, request, pk=None):
        job = self.get_object()
        if request.user.role != 'LABOUR':
            return Response({'error': 'Only labours can apply'}, status=status.HTTP_403_FORBIDDEN)
        
        application, created = JobApplication.objects.get_or_create(
            job=job,
            labour=request.user,
            defaults={'message': request.data.get('message', '')}
        )
        
        if not created:
            return Response({'error': 'Already applied'}, status=status.HTTP_400_BAD_REQUEST)
        
        Notification.objects.create(
            user=job.posted_by,
            title='New Job Application',
            message=f'{request.user.username} applied for {job.title}',
            notification_type='APPLICATION'
        )
        
        return Response(JobApplicationSerializer(application).data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'])
    def hire(self, request, pk=None):
        job = self.get_object()
        if job.posted_by != request.user:
            return Response({'error': 'Only job poster can hire'}, status=status.HTTP_403_FORBIDDEN)
        
        labour_id = request.data.get('labour_id')
        try:
            labour = User.objects.get(id=labour_id, role='LABOUR')
        except User.DoesNotExist:
            return Response({'error': 'Labour not found'}, status=status.HTTP_404_NOT_FOUND)
        
        job.assigned_to = labour
        job.status = 'ASSIGNED'
        job.save()
        
        JobApplication.objects.filter(job=job, labour=labour).update(status='ACCEPTED')
        JobApplication.objects.filter(job=job).exclude(labour=labour).update(status='REJECTED')
        
        Notification.objects.create(
            user=labour,
            title='Job Assigned',
            message=f'You have been hired for {job.title}',
            notification_type='JOB'
        )
        
        return Response({'message': 'Labour hired successfully'})


class JobApplicationViewSet(viewsets.ModelViewSet):
    queryset = JobApplication.objects.all()
    serializer_class = JobApplicationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        job_id = self.request.query_params.get('job_id')
        
        if job_id:
            return JobApplication.objects.filter(job_id=job_id)
        
        if user.role == 'LABOUR':
            return JobApplication.objects.filter(labour=user)
        elif user.role == 'CONTRACTOR':
            return JobApplication.objects.filter(job__posted_by=user)
        
        return JobApplication.objects.none()


class AttendanceViewSet(viewsets.ModelViewSet):
    queryset = Attendance.objects.all()
    serializer_class = AttendanceSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'LABOUR':
            return Attendance.objects.filter(labour=user)
        elif user.role == 'CONTRACTOR':
            return Attendance.objects.filter(job__posted_by=user)
        return Attendance.objects.all()
    
    @action(detail=False, methods=['post'])
    def checkin(self, request):
        job_id = request.data.get('job_id')
        lat = request.data.get('latitude')
        lng = request.data.get('longitude')
        
        try:
            job = Job.objects.get(id=job_id, assigned_to=request.user)
        except Job.DoesNotExist:
            return Response({'error': 'Job not found or not assigned'}, status=status.HTTP_404_NOT_FOUND)
        
        attendance, created = Attendance.objects.get_or_create(
            job=job,
            labour=request.user,
            date=timezone.now().date(),
            defaults={
                'check_in_time': timezone.now(),
                'check_in_lat': lat,
                'check_in_lng': lng
            }
        )
        
        if not created:
            return Response({'error': 'Already checked in today'}, status=status.HTTP_400_BAD_REQUEST)
        
        Notification.objects.create(
            user=job.posted_by,
            title='Worker Checked In',
            message=f'{request.user.username} checked in for {job.title}',
            notification_type='ATTENDANCE'
        )
        
        return Response(AttendanceSerializer(attendance).data)
    
    @action(detail=False, methods=['post'])
    def checkout(self, request):
        job_id = request.data.get('job_id')
        lat = request.data.get('latitude')
        lng = request.data.get('longitude')
        
        try:
            attendance = Attendance.objects.get(
                job_id=job_id,
                labour=request.user,
                date=timezone.now().date(),
                check_out_time__isnull=True
            )
        except Attendance.DoesNotExist:
            return Response({'error': 'No check-in found'}, status=status.HTTP_404_NOT_FOUND)
        
        attendance.check_out_time = timezone.now()
        attendance.check_out_lat = lat
        attendance.check_out_lng = lng
        
        duration = attendance.check_out_time - attendance.check_in_time
        attendance.hours_worked = duration.total_seconds() / 3600
        attendance.save()
        
        return Response(AttendanceSerializer(attendance).data)


class PaymentViewSet(viewsets.ModelViewSet):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        return Payment.objects.filter(Q(payer=user) | Q(receiver=user))
    
    @action(detail=False, methods=['post'])
    def initiate(self, request):
        job_id = request.data.get('job_id')
        amount = request.data.get('amount')
        
        try:
            job = Job.objects.get(id=job_id, posted_by=request.user)
        except Job.DoesNotExist:
            return Response({'error': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)
        
        payment = Payment.objects.create(
            job=job,
            payer=request.user,
            receiver=job.assigned_to,
            amount=amount,
            transaction_id=f'TXN{timezone.now().timestamp()}'
        )
        
        return Response(PaymentSerializer(payment).data)
    
    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        payment = self.get_object()
        payment.status = 'COMPLETED'
        payment.completed_at = timezone.now()
        payment.save()
        
        payment.job.status = 'COMPLETED'
        payment.job.save()
        
        Notification.objects.create(
            user=payment.receiver,
            title='Payment Received',
            message=f'You received ₹{payment.amount} for {payment.job.title}',
            notification_type='PAYMENT'
        )
        
        return Response({'message': 'Payment completed'})


class RatingViewSet(viewsets.ModelViewSet):
    queryset = Rating.objects.all()
    serializer_class = RatingSerializer
    permission_classes = [IsAuthenticated]
    
    def perform_create(self, serializer):
        rating_obj = serializer.save(given_by=self.request.user)
        
        user = rating_obj.given_to
        ratings = Rating.objects.filter(given_to=user)
        avg_rating = sum([r.rating for r in ratings]) / ratings.count()
        user.rating = round(avg_rating, 2)
        user.save()


class ChatMessageViewSet(viewsets.ModelViewSet):
    queryset = ChatMessage.objects.all()
    serializer_class = ChatMessageSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        other_user_id = self.request.query_params.get('user_id')
        
        if other_user_id:
            return ChatMessage.objects.filter(
                (Q(sender=user) & Q(receiver_id=other_user_id)) |
                (Q(sender_id=other_user_id) & Q(receiver=user))
            ).order_by('created_at')
        
        return ChatMessage.objects.filter(Q(sender=user) | Q(receiver=user))
    
    def perform_create(self, serializer):
        serializer.save(sender=self.request.user)


class NotificationViewSet(viewsets.ModelViewSet):
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user).order_by('-created_at')
    
    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        notification.is_read = True
        notification.save()
        return Response({'message': 'Marked as read'})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def search_labour(request):
    skill = request.query_params.get('skill', '')
    city = request.query_params.get('city', '')
    
    labours = User.objects.filter(role='LABOUR', is_available=True)
    
    if skill:
        labours = labours.filter(skills__icontains=skill)
    if city:
        labours = labours.filter(city__icontains=city)
    
    serializer = UserSerializer(labours, many=True)
    return Response(serializer.data)