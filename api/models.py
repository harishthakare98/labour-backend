from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    ROLE_CHOICES = [
        ('LABOUR', 'Labour'),
        ('CONTRACTOR', 'Contractor'),
        ('ADMIN', 'Admin'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='LABOUR')
    phone = models.CharField(max_length=15, unique=True)
    city = models.CharField(max_length=100, blank=True)
    profile_pic = models.ImageField(upload_to='profiles/', null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    
    # Labour specific
    skills = models.CharField(max_length=500, blank=True)
    wage_rate = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    experience_years = models.IntegerField(default=0)
    is_available = models.BooleanField(default=True)
    
    # Contractor specific
    company_name = models.CharField(max_length=200, blank=True)
    gst_number = models.CharField(max_length=50, blank=True)
    
    # Common
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.0)
    total_jobs = models.IntegerField(default=0)
    
    def __str__(self):
        return f"{self.username} ({self.role})"


class Job(models.Model):
    STATUS_CHOICES = [
        ('OPEN', 'Open'),
        ('ASSIGNED', 'Assigned'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    posted_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posted_jobs')
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_jobs')
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    location = models.CharField(max_length=200)
    city = models.CharField(max_length=100)
    skills_required = models.CharField(max_length=500)
    wage_offered = models.DecimalField(max_digits=10, decimal_places=2)
    duration_days = models.IntegerField(default=1)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OPEN')
    
    # Location coordinates
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.title} - {self.status}"


class JobApplication(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    labour = models.ForeignKey(User, on_delete=models.CASCADE, related_name='applications')
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('ACCEPTED', 'Accepted'),
        ('REJECTED', 'Rejected'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    applied_at = models.DateTimeField(auto_now_add=True)
    message = models.TextField(blank=True)
    
    class Meta:
        unique_together = ['job', 'labour']
    
    def __str__(self):
        return f"{self.labour.username} -> {self.job.title}"


class Attendance(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='attendances')
    labour = models.ForeignKey(User, on_delete=models.CASCADE, related_name='attendances')
    
    date = models.DateField(auto_now_add=True)
    check_in_time = models.DateTimeField(null=True, blank=True)
    check_out_time = models.DateTimeField(null=True, blank=True)
    
    check_in_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    check_in_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    
    check_out_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    check_out_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    
    hours_worked = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    is_verified = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.labour.username} - {self.date}"


class Payment(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='payments')
    payer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments_made')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments_received')
    
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    
    transaction_id = models.CharField(max_length=200, blank=True)
    payment_method = models.CharField(max_length=50, default='Razorpay')
    
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return f"₹{self.amount} - {self.status}"


class Rating(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='ratings')
    given_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ratings_given')
    given_to = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ratings_received')
    
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])  # 1 to 5 stars
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['job', 'given_by', 'given_to']
    
    def __str__(self):
        return f"{self.rating}★ - {self.given_to.username}"


class ChatMessage(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='messages', null=True, blank=True)
    
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.sender} -> {self.receiver}"


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    
    title = models.CharField(max_length=200)
    message = models.TextField()
    
    TYPE_CHOICES = [
        ('JOB', 'Job Related'),
        ('APPLICATION', 'Application'),
        ('PAYMENT', 'Payment'),
        ('ATTENDANCE', 'Attendance'),
        ('GENERAL', 'General'),
    ]
    notification_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='GENERAL')
    
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.title} - {self.user.username}"