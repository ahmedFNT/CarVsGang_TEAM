#include "TextureBuilder.h"
#include "Model_3DS.h"
#include "GLTexture.h"
#include <algorithm>
#include <glut.h>
#include <glew.h>
#include <math.h>
#include <iostream>
#include <string>
#include<string.h>
#include <stdlib.h>
#include <time.h>
#include <Windows.h>
#include <Mmsystem.h>
#include <mciapi.h>
#include <playsoundapi.h>
#include<chrono>
#include<thread>
#include <stdio.h>
#include <random>
#include <vector>
#include <tuple>




using namespace std;
#define GLUT_KEY_ESCAPE 27
#define DEG2RAD(a) (a * 0.0174532925)
//void setupLights();
void setupCamera();
void drawPlayer(double x, double y, double z, double rotation);
void setUpSecondLevel();
void setUpFirstLevel();
//================================================================================================//
int WIDTH = 1920;
int HEIGHT = 1080;
bool level1Passed = false;
bool bulletHitTarget = false;
bool collectedBullet = false;
bool collectedCoin = false;
bool displayRing = false;
float ringRotation = 0.0f;
int hitlevel1 = 0;
int preX = 1919 / 2, preY = 1079 / 2;
bool gameReady = false;
int level = 1;
GLuint tex;
GLuint tex1;
char title[] = "3D Model Loader Sample";
int silverCoins = 0;
int goldCoins = 0;
bool hasRed = false;
bool hasBlue = false;
bool win = false;
bool lose = false;
float scaleTarget = 0.1;
// 3D Projection Options
GLdouble fovy = 45.0;
GLdouble aspectRatio = (GLdouble)WIDTH / (GLdouble)HEIGHT;
GLdouble zNear = 0.1;
GLdouble zFar = 200;
int realtime = 120;
float rotation = 0.0f;
// Model Variables

Model_3DS model_1;

Model_3DS model_power;
Model_3DS model_target;
Model_3DS building;
Model_3DS building2;



//envioment 2
Model_3DS model_house;
Model_3DS model_tree;
Model_3DS model_tree1;
Model_3DS model_bush;
Model_3DS model_CJ;
// Textures
GLTexture tex_ground;
GLTexture leve12Ground;
GLTexture tex_box;
GLTexture tex_icecube;
GLTexture doorTex2;
GLTexture tex_bush;
int numtargets = 0;

//================================================================================================//
void addText(float x, float y, void* font, vector<char> vec) {//used to display text on screen
	glPushMatrix();
	glRasterPos2f(x, y);

	for (auto i = vec.begin(); i < vec.end(); i++) {
		glutBitmapCharacter(font, *i);
	}
	glPopMatrix();
}


void drawBitmapText(string s, float x, float y, float z) {
	glRasterPos3f(x, y, z);
	for (int i = 0; i < s.length(); i++) {
		glutBitmapCharacter(GLUT_BITMAP_TIMES_ROMAN_24, s.at(i));
	}
}



class Vector
{
public:
	GLdouble x, y, z;
	Vector() {}
	Vector(GLdouble _x, GLdouble _y, GLdouble _z) : x(_x), y(_y), z(_z) {}
	void operator +=(float value)
	{
		x += value;
		y += value;
		z += value;
	}
	void operator /=(float value)
	{
		x /= value;
		y /= value;
		z /= value;
	}
	void operator -=(Vector v) {
		x -= v.x;
		y -= v.y;
		z -= v.z;
	}
	Vector operator -(Vector v) {
		return Vector(x - v.x, y - v.y, z - v.z);
	}
	Vector operator +(Vector v) {
		return Vector(x + v.x, y + v.y, z + v.z);
	}
	void operator +=(Vector v) {
		x += v.x;
		y += v.y;
		z += v.z;
	}
	Vector operator*(float value) {
		return Vector(x * value, y * value, z * value);
	}
	Vector operator/(float value) {
		return Vector(x / value, y / value, z / value);
	}
	Vector operator *(Vector v) {//cross multiplication
		return Vector(y * v.z - z * v.y, z * v.x - x * v.z, x * v.y - y * v.x);
	}
	string toString() {
		return to_string(x) + " " + to_string(y) + " " + to_string(z);
	}
};
Vector unitVector(Vector b) {
	Vector unitVector = b / (sqrt(b.x * b.x + b.y * b.y + b.z * b.z));
	return unitVector;
}
double magnitude(Vector v) {
	return sqrt(v.x * v.x + v.y * v.y + v.z * v.z);
}
double dotProduct(Vector a, Vector b) {
	return a.x * b.x + a.y * b.y + a.z * b.z;
}
double rotation_angle(Vector a, Vector b) {
	// the angle between two vectors is to get the cos inverse of the dot product diviede by the magnitudes of the vectors 
	return DEG2RAD(acos(dotProduct(a, b) / (magnitude(a) * magnitude(b))));
}

GLdouble square(GLdouble num) {
	return num * num;
}
GLdouble getDistanceFromCenter(GLdouble x, GLdouble y, GLdouble z, Vector v2) {
	return (square(x - v2.x) + square(y - v2.y) + square(z - v2.z));
}





class Camera {
public:
	Vector Eye, At, Up;

	Camera(float EyeX = 7.6f, float EyeY = 2.35f, float EyeZ = 0.0f, float AtX = 0.0f, float AtY = 0.0f, float AtZ = 0.0f, float UpX = 0.0f, float UpY = 1.0f, float UpZ = 0.0f) {
		Eye = Vector(EyeX, EyeY, EyeZ);
		At = Vector(AtX, AtY, AtZ);
		Up = Vector(UpX, UpY, UpZ);
	}

	void moveX(float d) {
		Vector right = unitVector(Up * (At - Eye));
		right.y = 0;
		Eye = Eye + right * d;
		At = At + right * d;
	}

	void moveY(float d) {
		//Eye = Eye + unitVector(Up) * d;
		//At = At + unitVector(Up) * d;
		/* At.y = min(At.y, 3); */
		At.y += d;
		if (At.y > 5) At.y = 5;
		else if (At.y < -2) At.y = -2;


	}

	void moveZ(float d) {
		Vector view = unitVector(At - Eye);
		view.y = 0;
		Eye = Eye + view * d;
		At = At + view * d;
	}

	void rotateX(float a) {
		Vector view = unitVector(At - Eye);
		Vector right = unitVector(Up * (view));
		view = view * cos(DEG2RAD(a)) + Up * sin(DEG2RAD(a));
		Up = view * (right);
		At = Eye + view;
	}
	void rotateY(float a) {
		At = Eye + unitVector(At - Eye) * cos(DEG2RAD(a)) + unitVector(Up * (unitVector(At - Eye))) * sin(DEG2RAD(a));

	}
	void look() {
		gluLookAt(
			Eye.x, Eye.y, Eye.z,
			At.x, At.y, At.z,
			Up.x, Up.y, Up.z
		);
	}

};
Camera cam;

std::chrono::steady_clock::time_point ringStartTime;












class Player
{
public:
	GLdouble x, y, z, r;
	GLdouble speed = 0.2;
	Camera camera;
	bool left = false, right = false, front = false, back = false, isFirstPerson = true;
	Player(GLdouble _x, GLdouble _y, GLdouble _z, GLdouble _r) {
		x = _x; 
		y = _y; 
		z = _z;	
		r = _r;
	}

	void rotateY(double m) {
		if (isFirstPerson) {
			camera.Eye.x = x - .3 * cos(DEG2RAD(-r));
			camera.Eye.z = z - .3 * sin(DEG2RAD(-r));
			camera.Eye.y = 3;
			camera.At.x = x - 8 * cos(DEG2RAD(-r));
			camera.At.z = z - 8 * sin(DEG2RAD(-r));

		}
		else {
			camera.Eye.x = x + 5 * cos(DEG2RAD(-r));
			camera.Eye.z = z + 5 * sin(DEG2RAD(-r));
			camera.Eye.y = 5;
			camera.At.x = x - 8 * cos(DEG2RAD(-r));
			camera.At.z = z - 8 * sin(DEG2RAD(-r));
		}
		r += m;
		r = (r / 360 - (int)r / 360) * 360;

	}
	void moveY(double m) {
		camera.moveY(m);
	}


	void draw() {
		glPushMatrix();
		glTranslated(x, 0, z);
		glRotated(r, 0, 1, 0);
		glPushMatrix();
		glRotated(-90, 0, 1, 0);
		glScaled(1,1,1);
		model_1.Draw();
		glPopMatrix();
		glEnable(GL_TEXTURE_2D);
		glPushMatrix();
		glEnable(GL_TEXTURE_2D);
		glTranslated(-1, 1, -0.3);
		if (!isFirstPerson) glTranslated(.5, -.2, -.3);
		glRotated(180, 0, 1, 0);
		//glScaled(.01, .01, .01);
		glDisable(GL_TEXTURE_2D);
		glPopMatrix();

		// Draw the golden circle if the condition is met
		if ((collectedCoin || collectedBullet) && displayRing) {
			// Check if it's the first frame to draw the ring and record the start time
			if (ringStartTime == std::chrono::steady_clock::time_point()) {
				ringStartTime = std::chrono::steady_clock::now();
			}

			// Calculate the elapsed time
			auto currentTime = std::chrono::steady_clock::now();
			auto elapsedTime = std::chrono::duration_cast<std::chrono::seconds>(currentTime - ringStartTime).count();

			// Update the rotation angle based on elapsed time
			ringRotation = static_cast<float>(elapsedTime) / 1000.0f * 360.0f;

			// Draw the ring only if less than 3 seconds have passed
			if (elapsedTime < 5) {
				glPushMatrix();
				glColor3f(1, 1, 0.2);  // Golden color
				glTranslated(0, 3.5, 0);
				glRotatef(90, 1, 0, 0);
				glRotatef(ringRotation, 0, 1, 0);
				// Draw a torus (ring)
				glutSolidTorus(0.05, 0.3, 30, 20);  // Adjust inner and outer radius as needed
				glPopMatrix();
			}
			// Reset the timestamp when the condition is not met
			else {
				ringStartTime = std::chrono::steady_clock::time_point();
				displayRing = false;
			}
		}
		glPopMatrix();

	}

	void firstPerson() {
		isFirstPerson = true;
		camera.Up.x = 0;
		camera.Up.y = 1;
		camera.Up.z = 0;
		camera.Eye.x = x - .3 * cos(DEG2RAD(-r));
		camera.Eye.z = z - .3 * sin(DEG2RAD(-r));
		camera.Eye.y = 3;
		camera.At.x = x - 8 * cos(DEG2RAD(-r));
		camera.At.z = z - 8 * sin(DEG2RAD(-r));
	}

	void thirdPerson() {

		isFirstPerson = false;
		camera.Up.x = 0;
		camera.Up.y = 1;
		camera.Up.z = 0;
		camera.Eye.x = x + 5 * cos(DEG2RAD(-r));
		camera.Eye.z = z + 5 * sin(DEG2RAD(-r));
		camera.Eye.y = 5;
		camera.At.x = x - 8 * cos(DEG2RAD(-r));
		camera.At.z = z - 8 * sin(DEG2RAD(-r));
	}

	void update() {
		GLdouble dir = 0;
		if (isInWall())
			dir = isInWall();
		Vector look = camera.At - camera.Eye;
		if (left) {
			if (look.z >= 0 && dir == 2)
				return;
			if (look.z < 0 && dir == 1)
				return;
			if (look.x >= 0 && dir == 3)
				return;
			if (look.x < 0 && dir == 4)
				return;
			Vector vec = Vector(0, 0, 0);
			vec.x = camera.Eye.x;
			vec.y = camera.Eye.y;
			vec.z = camera.Eye.z;
			camera.moveX(speed);
			vec = camera.Eye - vec;
			x += vec.x;
			z += vec.z;
		}
		if (right) {
			if (look.z >= 0 && dir == 1)
				return;
			if (look.z < 0 && dir == 2)
				return;
			if (look.x >= 0 && dir == 4)
				return;
			if (look.x < 0 && dir == 3)
				return;
			Vector vec = Vector(0, 0, 0);
			vec.x = camera.Eye.x;
			vec.y = camera.Eye.y;
			vec.z = camera.Eye.z;
			camera.moveX(-speed);
			vec = camera.Eye - vec;
			x += vec.x;
			z += vec.z;
		}
		if (front) {
			if (look.x >= 0 && dir == 2)
				return;
			if (look.x < 0 && dir == 1)
				return;
			if (look.z >= 0 && dir == 4)
				return;
			if (look.z < 0 && dir == 3)
				return;
			//z -= speed;
			Vector vec = Vector(0, 0, 0);
			vec.x = camera.Eye.x;
			vec.y = camera.Eye.y;
			vec.z = camera.Eye.z;
			camera.moveZ(speed);
			vec = camera.Eye - vec;
			x += vec.x;
			z += vec.z;

		}
		if (back) {
			if (look.x >= 0 && dir == 1)
				return;
			if (look.x < 0 && dir == 2)
				return;
			if (look.z >= 0 && dir == 3)
				return;
			if (look.z < 0 && dir == 4)
				return;
			//z += speed;
			Vector vec = Vector(0, 0, 0);
			vec.x = camera.Eye.x;
			vec.y = camera.Eye.y;
			vec.z = camera.Eye.z;
			camera.moveZ(-speed);
			vec = camera.Eye - vec;
			x += vec.x;
			z += vec.z;
		}

		if (x > 19) {
			x = 19;
			if (isFirstPerson) firstPerson();
			else thirdPerson();

		}

		if (z > 19) {
			z = 19;
			if (isFirstPerson) firstPerson();
			else thirdPerson();

		}

		if (x < -19 && !level1Passed) {
			x = -19;
			if (isFirstPerson) firstPerson();
			else thirdPerson();

		}

		if (z < -19) {
			z = -19;
			if (isFirstPerson) firstPerson();
			else thirdPerson();

		}
		if (level1Passed) {

		}

	}



	int isInWall() {
		GLdouble radius = 1;
		GLdouble l; GLdouble w;
		if (level == 1) {

			if (abs(0 - x) <= radius + 2 / 2.0 && abs(0 - z) <= radius + 0.5 / 2.0) {
				GLdouble dirX = (0 - x);
				GLdouble dirZ = (0 - z);
				if (0 + 2 / 2.0 > x && x > 0 - 0.5 / 2.0) {
					if (dirZ >= 0)
						return 4;
					return 3;
				}
				if (0 + 0.5 / 2.0 > z && z > 0 - 0.5 / 2.0)
				{
					if (dirX >= 0)
						return 2;
					return 1;
				}
			}
			l = 2;// x
			w = 2;// z
			if (abs(8 - x) <= radius + l / 2.0 && abs(5 - z) <= radius + w / 2.0) {
				GLdouble dirX = (8 - x);
				GLdouble dirZ = (5 - z);
				if (8 + l / 2.0 > x && x > 8 - l / 2.0) {
					if (dirZ >= 0)
						return 4;
					return 3;
				}
				if (5 + w / 2.0 > z && z > 5 - w / 2.0)
				{
					if (dirX >= 0)
						return 2;
					return 1;
				}
			}

			if (abs(3 - x) <= radius + l / 2.0 && abs(-4 - z) <= radius + w / 2.0) {
				GLdouble dirX = (3 - x);
				GLdouble dirZ = (-4 - z);
				if (3 + l / 2.0 > x && x > 3 - l / 2.0) {
					if (dirZ >= 0)
						return 4;
					return 3;
				}
				if (-4 + w / 2.0 > z && z > -4 - w / 2.0)
				{
					if (dirX >= 0)
						return 2;
					return 1;
				}
			}

			if (abs(-10 - x) <= radius + l / 2.0 && abs(-10 - z) <= radius + w / 2.0) {
				GLdouble dirX = (-10 - x);
				GLdouble dirZ = (-10 - z);
				if (-10 + l / 2.0 > x && x > -10 - l / 2.0) {
					if (dirZ >= 0)
						return 4;
					return 3;
				}
				if (-10 + w / 2.0 > z && z > -10 - w / 2.0)
				{
					if (dirX >= 0)
						return 2;
					return 1;
				}
			}
		}
		if (level == 2) {
			l = 2.5;
			w = 2.5;
			if (abs(0 - x) <= radius + 2 / 2.0 && abs(0 - z) <= radius + 2 / 2.0) {
				GLdouble dirX = (0 - x);
				GLdouble dirZ = (0 - z);
				if (0 + 2 / 2.0 > x && x > 0 - 2 / 2.0) {
					if (dirZ >= 0)
						return 4;
					return 3;
				}
				if (0 + 2 / 2.0 > z && z > 0 - 2 / 2.0)
				{
					if (dirX >= 0)
						return 2;
					return 1;
				}
			}
			if (abs(8 - x) <= radius + l / 2.0 && abs(5 - z) <= radius + w / 2.0) {
				GLdouble dirX = (8 - x);
				GLdouble dirZ = (5 - z);
				if (8 + l / 2.0 > x && x > 8 - l / 2.0) {
					if (dirZ >= 0)
						return 4;
					return 3;
				}
				if (5 + w / 2.0 > z && z > 5 - w / 2.0)
				{
					if (dirX >= 0)
						return 2;
					return 1;
				}
			}

			if (abs(3 - x) <= radius + l / 2.0 && abs(-4 - z) <= radius + w / 2.0) {
				GLdouble dirX = (3 - x);
				GLdouble dirZ = (-4 - z);
				if (3 + l / 2.0 > x && x > 3 - l / 2.0) {
					if (dirZ >= 0)
						return 4;
					return 3;
				}
				if (-4 + w / 2.0 > z && z > -4 - w / 2.0)
				{
					if (dirX >= 0)
						return 2;
					return 1;
				}
			}

			if (abs(-10 - x) <= radius + l / 2.0 && abs(-10 - z) <= radius + w / 2.0) {
				GLdouble dirX = (-10 - x);
				GLdouble dirZ = (-10 - z);
				if (-10 + l / 2.0 > x && x > -10 - l / 2.0) {
					if (dirZ >= 0)
						return 4;
					return 3;
				}
				if (-10 + w / 2.0 > z && z > -10 - w / 2.0)
				{
					if (dirX >= 0)
						return 2;
					return 1;
				}
			}
		}



		return 0;
	}


};



Player player = Player(18, 2.35, 0, 0);


class PowerUp {
public:
	Vector pos;
	bool active;
	PowerUp(Vector _pos) : pos(_pos), active(true) {}
	void draw() {
		if (active) {
			glPushMatrix();
			glTranslatef(pos.x, pos.y, pos.z); // Use 'pos' for translation
			glScalef(0.1f, 0.1f, 0.1f); // Scale as needed
			glRotatef(rotation, 0, 1, 0); // Adjust rotation if necessary
			model_power.Draw(); // Assuming this is a valid model
			glPopMatrix();
		}
	}
	bool collect() {
		if (active && getDistanceFromCenter(player.x, player.y, player.z, pos) < square(0.5)) {
			active = false;     // Mark it as collected
			return true;       // Indicates that it was collected
		}
		return false; // Not collected
	}
};
PowerUp powerUp(Vector(11.5778, 2.35, -10.1411)); // Match with the drawn position
float originalSpeed = player.speed; // Store original speed
bool speedBoostActive = false; // Flag for speed boost
std::chrono::steady_clock::time_point speedBoostStartTime;






class targett {
public:
	Vector pos;
	int type;
	targett(Vector _pos, int _type) : pos(_pos), type(_type) {}
	// Method to draw the target only if it is not picked up
	void draw() {
		// If it's picked up, return without drawing
		if (pos.y < -90) { // Assuming position being way below the expected ground level indicates it's picked up
			return;
		}

		glPushMatrix();
		glTranslated(pos.x, pos.y, pos.z);
		glRotated(180, 0, 1, 0);
		glScaled(1, 1, 1);
		model_target.Draw();
		glPopMatrix();
	}

	void pickUp() {
		// Check if the player is close enough to collect the target
		if (getDistanceFromCenter(player.x, player.y, player.z, pos) < square(1)) {
			pos = Vector(0, -100, 0);  // Move "picked up" item below the ground
			numtargets += 1;           // Increment the bullet counter
			collectedBullet = true;    // Mark as collected
			displayRing = true;        // Trigger ring display
		}
	}
};



targett target1 = targett(Vector(10, 2, -15), 0),
		target2 = targett(Vector(10, 2, 15), 0),
		target3 = targett(Vector(10, 2, 11), 0),
		target4 = targett(Vector(10, 2, -11), 0),
		target5 = targett(Vector(10, 2, 7), 0);







void playerUpdate(int x) {
	player.update();
	glutTimerFunc(20, playerUpdate, 0);
}



void drawBox() {
	glEnable(GL_TEXTURE_2D);
	glBindTexture(GL_TEXTURE_2D, tex_box.texture[0]);
	glBegin(GL_QUADS);
	glTexCoord2f(0.0f, 0.0f); glVertex3f(-0.5f, -0.5f, 0.5f);
	glTexCoord2f(1.0f, 0.0f); glVertex3f(0.5f, -0.5f, 0.5f);
	glTexCoord2f(1.0f, 1.0f); glVertex3f(0.5f, 0.5f, 0.5f);
	glTexCoord2f(0.0f, 1.0f); glVertex3f(-0.5f, 0.5f, 0.5f);
	glTexCoord2f(1.0f, 0.0f); glVertex3f(-0.5f, -0.5f, -0.5f);
	glTexCoord2f(1.0f, 1.0f); glVertex3f(-0.5f, 0.5f, -0.5f);
	glTexCoord2f(0.0f, 1.0f); glVertex3f(0.5f, 0.5f, -0.5f);
	glTexCoord2f(0.0f, 0.0f); glVertex3f(0.5f, -0.5f, -0.5f);
	glTexCoord2f(1.0f, 0.0f); glVertex3f(0.5f, -0.5f, 0.5f);
	glTexCoord2f(1.0f, 1.0f); glVertex3f(0.5f, 0.5f, 0.5f);
	glTexCoord2f(0.0f, 1.0f); glVertex3f(0.5f, 0.5f, -0.5f);
	glTexCoord2f(0.0f, 0.0f); glVertex3f(0.5f, -0.5f, -0.5f);
	glTexCoord2f(0.0f, 0.0f); glVertex3f(-0.5f, -0.5f, 0.5f);
	glTexCoord2f(1.0f, 0.0f); glVertex3f(-0.5f, -0.5f, -0.5f);
	glTexCoord2f(1.0f, 1.0f); glVertex3f(-0.5f, 0.5f, -0.5f);
	glTexCoord2f(0.0f, 1.0f); glVertex3f(-0.5f, 0.5f, 0.5f);
	glTexCoord2f(0.0f, 1.0f); glVertex3f(-0.5f, 0.5f, 0.5f);
	glTexCoord2f(0.0f, 0.0f); glVertex3f(0.5f, 0.5f, 0.5f);
	glTexCoord2f(1.0f, 0.0f); glVertex3f(0.5f, 0.5f, -0.5f);
	glTexCoord2f(1.0f, 1.0f); glVertex3f(-0.5f, 0.5f, -0.5f);
	glTexCoord2f(1.0f, 1.0f); glVertex3f(-0.5f, -0.5f, 0.5f);
	glTexCoord2f(0.0f, 1.0f); glVertex3f(-0.5f, -0.5f, -0.5f);
	glTexCoord2f(0.0f, 0.0f); glVertex3f(0.5f, -0.5f, -0.5f);
	glTexCoord2f(1.0f, 0.0f); glVertex3f(0.5f, -0.5f, 0.5f);
	glEnd();
	glDisable(GL_TEXTURE_2D); 
};





void LoadAssets()
{
	model_1.Load("Models/Jeep/Jeep_Renegade_2016.3ds");
	model_target.Load("Models/house/gta.3ds");
	model_power.Load("Models/untitled.3ds");
	building.Load("Models/building111/Small_Building_1.3ds");
	building2.Load("Models/3DS-02/Building-02.3ds");

	///envioment 2
	model_house.Load("Models/house/uploads_files_673989_model_dom_2.3DS");
	//model_tree.Load("Models/tree/Date Palm.3ds");
	//model_tree1.Load("Models/tree/Tree1.3ds");hemlock.3ds
	model_tree1.Load("Models/tree/hemlock.3ds");
	model_bush.Load("Models/bush/Bush2.3ds");
	model_CJ.Load("Models/tree/cj.3ds");
	// Loading texture files	
	//tex_bush.Load("Models/bush/bush_text.bmp");
	tex_ground.Load("Textures/ground.bmp");
	leve12Ground.Load("Textures/ground1.bmp");
	tex_ground.Load("Textures/sand.bmp");
	tex_box.Load("Textures/wood.bmp");
	loadBMP(&tex, "Textures/blu-sky-3.bmp", true);
}


void updatee() {
	rotation += 0.001; 
	printf("nn%d", realtime);
	if (scaleTarget >= 0.15)
		scaleTarget -= 0.001;
	else
		scaleTarget += 0.001;
	if (powerUp.collect()) {
		cout << "Power-up collected!\n"; // Debug message
		originalSpeed = player.speed; // Store original speed
		player.speed *= 2; // Double the speed
		speedBoostActive = true; // Activate the speed boost
		speedBoostStartTime = std::chrono::steady_clock::now(); // Start timer
	}

	// Check if speed boost duration has elapsed
	if (speedBoostActive) {
		auto currentTime = std::chrono::steady_clock::now();
		auto elapsedTime = std::chrono::duration_cast<std::chrono::seconds>(currentTime - speedBoostStartTime).count();
		if (elapsedTime > 5) { // 5 seconds of speed boost
			player.speed = originalSpeed; // Revert back to original speed
			speedBoostActive = false; // Deactivate speed boost
		}
	}
}

void RenderGround()
{
	glColor3f(0.6, 0.6, 0.6);
	glEnable(GL_TEXTURE_2D);	
	if (level == 1) glBindTexture(GL_TEXTURE_2D, tex_ground.texture[0]);

	else { 
		
		glBindTexture(GL_TEXTURE_2D, leve12Ground.texture[0]); 
		glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT);
		glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT);
		glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
		glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
		  /*glEnable(GL_TEXTURE_2D);*/
	};


	

	glPushMatrix();


	glBegin(GL_QUADS);
	glNormal3f(0, 1, 0);

	// Bottom-left corner
	glTexCoord2f(0, 0);
	glVertex3f(-200, 0, -200);

	// Bottom-right corner
	glTexCoord2f(50, 0);
	glVertex3f(200, 0, -200);

	// Top-right corner
	glTexCoord2f(50, 50);
	glVertex3f(200, 0, 200);

	// Top-left corner
	glTexCoord2f(0, 50);
	glVertex3f(-200, 0, 200);

	glEnd();
	glPopMatrix();



	glColor3f(1, 1, 1);	
}


void setUpFirstLevel() {
	loadBMP(&tex, "Textures/blu-sky-3.bmp", true);
	RenderGround();

	glPushMatrix();
	glTranslatef(8, 0, 5);
	glScalef(2.0f, 5.0f, 2.0f);
	glRotatef(rotation, 0, 1, 0);
	drawBox();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(10,2, 10);
	glScalef(0.2f, 0.5, 0.2f);
	glRotatef(rotation, 0, 1, 0);
	model_power.Draw();
	glTranslatef(-18, 0, 5);
	glScalef(1, 2.5f, 1.0f);
	glRotatef(90, 0, 1, 0);
	building.Draw();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(-18, 0, -5);
	glScalef(0.1, 0.2f, 0.1f);
	glRotatef(90, 0, 1, 0);
	building2.Draw();
	glPopMatrix();


	powerUp.draw();

	target1.draw();
	target1.pickUp();
	target2.draw();
	target2.pickUp();
	target3.draw();
	target3.pickUp();
	target4.draw();
	target4.pickUp();
	target5.draw();
	target5.pickUp();
	gameReady = true;
}

void refresh(int) { // 100 frames per second
	glutPostRedisplay();
	glutTimerFunc(20, refresh, 0);
}


void setUpSecondLevel() {

	RenderGround();

	glPushMatrix();
	glTranslatef(15, 3.8, -20);
	glScalef(3.2, 3.1, 3.2);
	model_tree1.Draw();
	glPopMatrix();

	// Draw Tree Model
	glPushMatrix();
	glTranslatef(7, 3.8, -10);
	glScalef(3.2, 3.1, 3.2);
	model_tree1.Draw();
	glPopMatrix();

	// Draw Tree Model
	glPushMatrix();
	glTranslatef(20, 3.8, 10);
	glScalef(3.2, 3.1, 3.2);
	model_tree1.Draw();
	glPopMatrix();


	// Draw Tree Model
	glPushMatrix();
	glTranslatef(9, 3.8, 6);
	glScalef(3.2, 3.1, 3.2);
	model_tree1.Draw();
	glPopMatrix();

	//left side
	// Draw Tree Model
	glPushMatrix();
	glTranslatef(-15, 3.8, -20);
	glScalef(3.2, 3.1, 3.2);
	model_tree1.Draw();
	glPopMatrix();

	// Draw Tree Model
	glPushMatrix();
	glTranslatef(-7, 3.8, -10);
	glScalef(3.2, 3.1, 3.2);
	model_tree1.Draw();
	glPopMatrix();

	// Draw Tree Model
	glPushMatrix();
	glTranslatef(-20, 3.8, 10);
	glScalef(3.2, 3.1, 3.2);
	model_tree1.Draw();
	glPopMatrix();


	// Draw Tree Model
	glPushMatrix();
	glTranslatef(-9, 3.8, 6);
	glScalef(3.2, 3.1, 3.2);
	model_tree1.Draw();
	glPopMatrix();


	// Draw Bush Model 
	glPushMatrix();
	glTranslatef(8.6, 0.3, 13);
	glScalef(0.001, 0.0025, 0.001);
	glScalef(0.5, 0.5, 0.5);
	model_bush.Draw();
	glPopMatrix();

	//// Draw Bush Model 
	glPushMatrix();
	glTranslatef(-16.6, 0.3, -11);
	glScalef(0.001, 0.0025, 0.001);
	glScalef(0.5, 0.5, 0.5);	
	model_bush.Draw();
	glPopMatrix();


	//// Draw Bush Model 
	glPushMatrix();
	glTranslatef(16.6, 0.3, -11);
	glScalef(0.001, 0.0025, 0.001);
	glScalef(0.5, 0.5, 0.5);	
	model_bush.Draw();
	glPopMatrix();

	//// Draw Bush Model 
	glPushMatrix();
	glTranslatef(16.6, 0.3, -21);
	glScalef(0.001, 0.0025, 0.001);
	glScalef(0.5, 0.5, 0.5);	
	model_bush.Draw();
	glPopMatrix();

	//// Draw Bush Model 
	glPushMatrix();
	glTranslatef(-16.6, 0.3, -21);
	glScalef(0.001, 0.0025, 0.001);
	glScalef(0.5, 0.5, 0.5);	
	model_bush.Draw();
	glPopMatrix();


	//// Draw Bush Model 
	glPushMatrix();
	glTranslatef(4.6, 0.3, 23);
	glScalef(0.001, 0.0025, 0.001);
	glScalef(0.5, 0.5, 0.5);
	model_bush.Draw();
	glPopMatrix();

	//// Draw Bush Model 
	glPushMatrix();
	glTranslatef(-4.6, 0.3, 21);
	glScalef(0.001, 0.0025, 0.001);
	glScalef(0.5, 0.5, 0.5);
	model_bush.Draw();
	glPopMatrix();


	//// Draw Bush Model 
	glPushMatrix();
	glTranslatef(-24.6, 0.3, 21);
	glScalef(0.001, 0.0025, 0.001);
	glScalef(0.5, 0.5, 0.5);
	model_bush.Draw();
	glPopMatrix();

	//// Draw Bush Model 
	glPushMatrix();
	glTranslatef(-2.6, 0.3, -21);
	glScalef(0.001, 0.0025, 0.001);
	glScalef(0.5, 0.5, 0.5);
	model_bush.Draw();
	glPopMatrix();

	//// Draw Bush Model 
	glPushMatrix();
	glTranslatef(-12.6, 0.3, -21);
	glScalef(0.001, 0.0025, 0.001);
	glScalef(0.5, 0.5, 0.5);
	model_bush.Draw();
	glPopMatrix();


	glPushMatrix();
	glTranslatef(3, 0, 10);
	glRotatef(90, 1, 0, 0);
	glScalef(0.05, 0.05, 0.05);
	model_CJ.Draw();
	glPopMatrix();


	// Draw house Model
	glPushMatrix();

	glTranslatef(4.6, -0.12, 3);

	glScalef(0.025, 0.04, 0.025);


	glRotatef(0.f, 1, 0, 0);
	model_house.Draw();
	glPopMatrix();
	gameReady = true;
}






void Keyboard(unsigned char key, int x, int y) {
	float d = 0.2;
	Vector gunVector = Vector(player.x - 0.5 * sin(DEG2RAD(player.r)), 2, player.z - .5 * cos(DEG2RAD(player.r)));
	switch (key) {
	case 'w':
		player.front = true;
		//player.camera.moveY(d);
		break;
	case 's':
		player.back = true;
		//player.camera.moveY(-d);
		break;
	case 'a':
		player.left = true;
		//player.camera.moveX(d);
		break;
	case 'd':
		player.right = true;
		//player.camera.moveX(-d);
		break;
	case 'z':
		player.firstPerson();
		break;
	case 'x':
		player.thirdPerson();
		break;
	case 'i':
		player.camera.Eye.y += .1;
		break;
	case 'k':
		player.camera.Eye.y -= .1;
		break;
	case 'j':
		player.camera.Eye.x += .1;
		break;
	case 'l':
		player.camera.Eye.x -= .1;
		break;
	case GLUT_KEY_ESCAPE:
		exit(EXIT_SUCCESS);
		/*case ' ':
			player.teleport();
			break;*/
	case ']':
		hasBlue = true;
		hasRed = true;
		level = 2;
		setUpSecondLevel();
		player.x = -15;
		player.z = 0;
		player.r = 180;
		break;
	}

}

void keyUp(unsigned char key, int x, int y) {

	switch (key) {
	case 'w':
		player.front = false;
		//player.camera.moveY(d);s
		break;
	case 's':
		player.back = false;
		//player.camera.moveY(-d);
		break;
	case 'a':
		player.left = false;
		//player.camera.moveX(d);
		break;
	case 'd':
		player.right = false;
		//player.camera.moveX(-d);
		break;
	case 'q':
		//player.camera.moveZ(d);
		break;
	case 'e':
		break;
	case '1':
		//player.firstPerson();
		break;
	case GLUT_KEY_ESCAPE:
		exit(EXIT_SUCCESS);
	}
}


void Special(int key, int x, int y) {
	float a = 2.0;
	switch (key) {
	case GLUT_KEY_UP:
		player.front = true;
		break;
	case GLUT_KEY_DOWN:
		player.back = true;
		break;
	case GLUT_KEY_LEFT:
		player.left = true;
		break;
	case GLUT_KEY_RIGHT:
		player.right = true;
		break;
	}
}



void mouseMove(int x, int y) {

	if (!gameReady)
	{
		return;
	}
	if (x > preX) {
		player.rotateY(-1);

	}
	else if (x < preX) {
		player.rotateY(1);

	}

	if (y > preY) {
		player.moveY(-0.1);
	}
	else if (y < preY) {
		player.moveY(0.1);
	}

	if (x == 0 || x == 1919 || y == 0 || y == 1079) {
		glutWarpPointer(1919 / 2, 1079 / 2);
		preX = 1919 / 2;
		preY = 1079 / 2;
	}
	else {
		preX = x;
		preY = y;
	}
}



bool ending = false;



void sunlight(float intensity) {
	glEnable(GL_DEPTH_TEST);
	glEnable(GL_LIGHTING);
	glEnable(GL_LIGHT0);
	GLfloat light_position[] = { 0.0, 0.0, 5.0, 1.0 };
	GLfloat sunlight_color[] = { 8.0,8.0, 8.0, 1.0 }; 

	// Adjust the intensity by scaling the diffuse color
	for (int i = 0; i < 3; ++i) {
		sunlight_color[i] += intensity;
	}
	glLightfv(GL_LIGHT0, GL_POSITION, light_position);
	glLightfv(GL_LIGHT0, GL_DIFFUSE, sunlight_color);
}

float calculateIntensity(float time) {
	return 5.0f * std::sin(time * 0.1f);
}
void moonlight() {
	glEnable(GL_DEPTH_TEST);
	glEnable(GL_LIGHTING);
	glEnable(GL_LIGHT0);
	GLfloat radius = 10.0;
	GLfloat angular_speed = 0.1;
	GLfloat light_x = radius * cos(angular_speed * realtime);
	GLfloat light_y = radius * sin(angular_speed * realtime);
	GLfloat light_position[] = { light_x, light_y, 10.0, 1.0 };
	GLfloat moonlight_color[] = { 0.8, 0.8, 1.0, 1.0 }; // Cool moonlight color
	glLightfv(GL_LIGHT0, GL_POSITION, light_position);
	glLightfv(GL_LIGHT0, GL_DIFFUSE, moonlight_color);

}
void decrementRealtime() {
	static auto startTime = std::chrono::steady_clock::now();

	// Calculate the elapsed real-time
	auto endTime = std::chrono::steady_clock::now();
	auto elapsedSeconds = std::chrono::duration_cast<std::chrono::seconds>(endTime - startTime).count();

	// Decrement real-time based on the elapsed real-time
	if (realtime != 0)
		realtime = 120 - static_cast<int>(elapsedSeconds);
	else
		realtime = 0;
}

int last = 0;


void renderBitmapString(const char* str, float x, float y) {
	glDisable(GL_LIGHTING);
	glMatrixMode(GL_PROJECTION);
	glPushMatrix();
	glLoadIdentity();
	gluOrtho2D(0, WIDTH, 0, HEIGHT);
	glMatrixMode(GL_MODELVIEW);
	glPushMatrix();
	glLoadIdentity();

	glRasterPos2f(x, y);

	while (*str) {
		glutBitmapCharacter(GLUT_BITMAP_TIMES_ROMAN_24, *str);
		++str;
	}
	glEnable(GL_LIGHTING);
	glMatrixMode(GL_PROJECTION);
	glPopMatrix();
	glMatrixMode(GL_MODELVIEW);
	glPopMatrix();

}


void myDisplay(void)
{
	glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
	if (win) {
		glPushMatrix();
		glColor3f(1, 1, 1);
		std::string winStr = "YOU WIN!! <3";
		glPopMatrix();
		renderBitmapString(winStr.c_str(), 200.0f, glutGet(GLUT_WINDOW_HEIGHT) - 200.0f);

	}
	if (lose) {
		glPushMatrix();
		glColor3f(1, 1, 1);
		std::string winStr = "YOU LOST..</3";
		glPopMatrix();
		renderBitmapString(winStr.c_str(), 200.0f, glutGet(GLUT_WINDOW_HEIGHT) - 200.0f);
	}
	// Update real-time
	if (!win && !lose) {
		decrementRealtime();

	}
	if (numtargets == 5) {
		win = true;
		last++;
	}
	if ((realtime == 0) && last == 0) {
		lose = true;
		printf("ZZZZZZZZZZZZZZZZ1");
		last++;
	}

	if (realtime > 60) {
		float intensity = calculateIntensity(realtime);
		sunlight(intensity);
	}
	else {
		moonlight();
	}
	setupCamera();
	glPushMatrix();
	GLUquadricObj* qobj;
	qobj = gluNewQuadric();
	glTranslated(50, 0, 0);
	glRotated(90, 1, 0, 1);
	glBindTexture(GL_TEXTURE_2D, tex);
	gluQuadricTexture(qobj, true);
	gluQuadricNormals(qobj, GL_SMOOTH);
	gluSphere(qobj, 100, 100, 100);
	gluDeleteQuadric(qobj);
	glPopMatrix();

	if (level == 1) {
		setUpFirstLevel();
	}

	player.draw();
	if (level != 1) {
		setUpSecondLevel();
	}

	if (!level1Passed && level != 2) {
		if (abs(player.x + 18) < 2 && abs(player.z - 17) < 2) {
			level1Passed = true;

		}
	}

	glDisable(GL_TEXTURE_2D);
	glMatrixMode(GL_PROJECTION);
	glLoadIdentity();
	glOrtho(0, 1920, 0, 1080, -1, 1);
	glMatrixMode(GL_MODELVIEW);
	glLoadIdentity();

	vector<char> message;
	glColor3f(1, 1, 1);


	for (int i = 0; i < 11; i++) {
		message.push_back("Hits "[i]);
	}
	if (numtargets == -1) {
		numtargets++;
		message.push_back(48 + numtargets);
		numtargets--;
	}
	else {
		message.push_back(48 + numtargets);
		addText(30, 910, GLUT_BITMAP_TIMES_ROMAN_24, message);

		message.clear();

		glColor3f(1, 1, 1); //level
		for (int i = 0; i < 6; i++) {
			message.push_back("Level "[i]);
		}
		message.push_back(48 + level);
		addText(30, 970, GLUT_BITMAP_TIMES_ROMAN_24, message);
		message.clear();
		glColor3f(1, 1, 1); //level
		for (int i = 0; i < 6; i++) {
			message.push_back("Time  "[i]);
		}
		if (realtime < 100) {
			message.push_back('0' + realtime / 10);
			message.push_back('0' + realtime % 10);
		}
		else {
			message.push_back('0' + realtime / 100);
			message.push_back('0' + (realtime % 100) / 10);
			message.push_back('0' + realtime % 10);
		}

		addText(30, 1030, GLUT_BITMAP_TIMES_ROMAN_24, message);
		glEnable(GL_TEXTURE_2D);
		glutSwapBuffers();
		printf("" + win);
		glFlush();
	}
}


void setupCamera() {
	glMatrixMode(GL_PROJECTION);
	glLoadIdentity();
	gluPerspective(60, 640 / 480, 0.001, 100);
	glMatrixMode(GL_MODELVIEW);
	glLoadIdentity();
	player.camera.look();
}

void main(int argc, char** argv)
{
	glutInit(&argc, argv);
	glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH);
	glutInitWindowSize(WIDTH, HEIGHT);
	glutInitWindowPosition(-150, -150);
	glutCreateWindow(title);
	//glutFullScreen();
	glutSetCursor(GLUT_CURSOR_NONE);
	glutPassiveMotionFunc(mouseMove);
	LoadAssets();
	glutDisplayFunc(myDisplay);
	glutIdleFunc(updatee);
	glutTimerFunc(10, playerUpdate, 0);
	glutTimerFunc(10, refresh, 0);
	glutKeyboardFunc(Keyboard);
	glutKeyboardUpFunc(keyUp);
	glutSpecialFunc(Special);
	glEnable(GL_DEPTH_TEST);
	glEnable(GL_NORMALIZE);
	glEnable(GL_COLOR_MATERIAL);
	glShadeModel(GL_SMOOTH);
	glEnable(GL_DEPTH_TEST);
	glDepthFunc(GL_LEQUAL);
	glutWarpPointer(1919 / 2, 1079 / 2);
	glutMainLoop();
}