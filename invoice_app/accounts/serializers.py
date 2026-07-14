from rest_framework import serializers
from django.contrib.auth.models import User

class RegisterSerializer(serializers.ModelSerializer):
    password=serializers.CharField(
        write_only=True,
        min_length=6,
        required=True
    )
    email=serializers.EmailField(
        required=False,
        allow_blank=True
    )

    first_name=serializers.CharField(
        required=False,
        allow_blank=True
    )

    last_name=serializers.CharField(
        required=False,
        allow_blank=True
    )

    class Meta:
        model= User
        fields=[
            'username',
            'password',
            'email',
            'first_name',
            'last_name',
        ]

    def validate_username(self , value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("Username Already Exists")
        return value
    
    def create(self , validate_data):
        return User.objects.create_user(
            username=validate_data['username'],
            password=validate_data['password'],
            email = validate_data.get('email', ''),
            first_name=validate_data.get('first_name',''),
            last_name=validate_data.get('last_name','')
        )