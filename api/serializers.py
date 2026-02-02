from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import *

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'phone', 'role', 'city', 
                  'skills', 'wage_rate', 'experience_years', 'is_available',
                  'company_name', 'gst_number', 'rating', 'total_jobs', 
                  'profile_pic', 'is_verified']
        read_only_fields = ['id', 'rating', 'total_jobs', 'is_verified']


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'phone', 'role', 'city']
    
    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            phone=validated_data['phone'],
            role=validated_data['role'],
            city=validated_data.get('city', ''),
            password=validated_data['password']
        )
        return user


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)
    
    def validate(self, data):
        user = authenticate(**data)
        if user and user.is_active:
            return user
        raise serializers.ValidationError("Invalid credentials")


class JobSerializer(serializers.ModelSerializer):
    posted_by_name = serializers.CharField(source='posted_by.username', read_only=True)
    assigned_to_name = serializers.CharField(source='assigned_to.username', read_only=True)
    
    class Meta:
        model = Job
        fields = '__all__'
        read_only_fields = ['posted_by', 'assigned_to', 'status']


class JobApplicationSerializer(serializers.ModelSerializer):
    labour_name = serializers.CharField(source='labour.username', read_only=True)
    labour_rating = serializers.DecimalField(source='labour.rating', max_digits=3, decimal_places=2, read_only=True)
    
    class Meta:
        model = JobApplication
        fields = '__all__'
        read_only_fields = ['labour', 'status', 'applied_at']


class AttendanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attendance
        fields = '__all__'
        read_only_fields = ['labour', 'job', 'date']


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = '__all__'
        read_only_fields = ['payer', 'receiver', 'created_at']


class RatingSerializer(serializers.ModelSerializer):
    given_by_name = serializers.CharField(source='given_by.username', read_only=True)
    
    class Meta:
        model = Rating
        fields = '__all__'
        read_only_fields = ['given_by', 'created_at']


class ChatMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.username', read_only=True)
    
    class Meta:
        model = ChatMessage
        fields = '__all__'
        read_only_fields = ['sender', 'created_at']


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = '__all__'
        read_only_fields = ['user', 'created_at']