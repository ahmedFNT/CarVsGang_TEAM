#include "TextureBuilder.h"
#include "Model_3DS.h"
#include "GLTexture.h"
#include <algorithm>
#include <glut.h>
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
bool level1Elevator = false;
bool elv1 = false;
bool doorOpen = false;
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
int collectbullet = 0;
int collectcoin = 0;
float scaleTarget = 0.1;
// 3D Projection Options
GLdouble fovy = 45.0;
GLdouble aspectRatio = (GLdouble)WIDTH / (GLdouble)HEIGHT;
GLdouble zNear = 0.1;
GLdouble zFar = 200;

int hit1 = 0;
int hit2 = 0;
int hit3 = 0;
int realtime = 120;
float rotation = 0.0f;


// Model Variables

Model_3DS model_gun;
Model_3DS model_display;
Model_3DS model_terror;
Model_3DS model_1;
Model_3DS model_2;
Model_3DS model_3;
Model_3DS model_4;
Model_3DS model_vending;
Model_3DS model_goldCoin;
Model_3DS model_silverCoin;
Model_3DS model_key;
Model_3DS model_target;
Model_3DS model_bullet;
Model_3DS model_icecube;
Model_3DS model_snowman;
Model_3DS moon;


// Textures
GLTexture tex_ground;
GLTexture leve12Ground;
GLTexture wallTex;
GLTexture level2Wall;
GLTexture boarderWall;
GLTexture doorTex1;
GLTexture goldTex;
GLTexture silverTex;
GLTexture elevatorTex;
GLTexture slider;
GLTexture red;
GLTexture portalTex;
GLTexture tex_box;
GLTexture doorT;
GLTexture snowGround;
GLTexture tex_icecube;
GLTexture doorTex2;



int numBullets = 7;
bool bullet1hit = false;
bool bullet2hit = false;
bool bullet3hit = false;
//================================================================================================//
void drawCylinder(GLdouble r, GLdouble h) {
	glPushMatrix();
	glRotated(-90, 1, 0, 0);
	GLUquadricObj* quad;
	quad = gluNewQuadric();
	gluCylinder(quad, r / 5.0, r / 5.0, h, 10, 10);
	glPopMatrix();
}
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
	//================================================================================================//
	// Operator Overloading; In C++ you can override the behavior of operators for you class objects. //
	// Here we are overloading the += operator to add a given value to all vector coordinates.        //
	//================================================================================================//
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



class Door {
public:
	Vector pos;
	GLdouble l = 2, h = 6, w = 5;
	Door() {};
	Door(Vector _pos) {
		pos = _pos;
	}
	void draw() {
		glPushMatrix();

		//	glDisable(GL_LIGHTING);

		glColor3f(1, 1, 1);
		glTranslated(pos.x, pos.y, pos.z);

		glEnable(GL_TEXTURE_2D);

		if (level == 1) {
			glBindTexture(GL_TEXTURE_2D, doorT.texture[0]);
		}
		else {
			glBindTexture(GL_TEXTURE_2D, doorTex2.texture[0]);
		}


		glPushMatrix();

		glColor3f(1, 1, 1);
		glBegin(GL_QUADS);
		glNormal3f(1, 0, 0);
		glTexCoord2f(0, 0);
		glVertex3f(-l / 2, 0, w / 2);
		glTexCoord2f(1, 0);
		glVertex3f(-l / 2, h, w / 2);
		glTexCoord2f(1, 1);
		glVertex3f(-l / 2, h, -w / 2);
		glTexCoord2f(0, 1);
		glVertex3f(-l / 2, 0, -w / 2);
		glEnd();
		glPopMatrix();






		//	glEnable(GL_LIGHTING);	// Enable lighting again for other entites coming throung the pipeline.
		glColor3f(1, 1, 1);	// Set material back to white instead of grey used for the ground texture.
		glDisable(GL_TEXTURE_2D);

		glPopMatrix();
	}

};

Door door = Door(Vector(-19, 0, 0));

void doorSlideUp(int x) {
	if (door.pos.y < 6) {
		door.pos.y += .1;
		glutTimerFunc(100, doorSlideUp, x);
	}
	else {
		if (x == 1) {
			doorOpen = true;
		}
	}
}
void doorSlideDown(int x) {
	if (door.pos.y > 0) {
		door.pos.y -= .1;
		glutTimerFunc(100, doorSlideDown, x);
	}
	else if (x == 1) {
		level = 2;
		setUpSecondLevel();
	}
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
		/*Vector temp1 = Eye + Vector(0, 0, 0);
		Vector temp2 = At + Vector(0, 0, 0);
		temp1.y = 0;
		temp2.y = 0;
		GLdouble atY = At.y;
		Vector view = unitVector(temp2 - temp1);
		Vector right = unitVector(Up * (view));
		view = view * cos(DEG2RAD(a)) + right * sin(DEG2RAD(a));
		right = view * (Up);
		At = Eye + view;
		At.y = atY;*/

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

// Define a timestamp variable
std::chrono::steady_clock::time_point ringStartTime;












class Player
{
public:
	GLdouble x, y, z, r;
	GLdouble speed = 0.2;
	Camera camera;
	bool left = false, right = false, front = false, back = false, isFirstPerson = true;

	//tuple<Shot, Shot> shots;
	Player(GLdouble _x, GLdouble _y, GLdouble _z, GLdouble _r) {
		x = _x; // x coord of the center point
		y = _y; // y coord of the center point
		z = _z;	// z coord of the center point
		r = _r;	// rotation angle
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
		glScaled(0.008,0.008,0.008);
		model_1.Draw();
		glPopMatrix();

		glEnable(GL_TEXTURE_2D);
		glPushMatrix();
		glEnable(GL_TEXTURE_2D);
		glTranslated(-1, 1, -0.3);
		if (!isFirstPerson) glTranslated(.5, -.2, -.3);
		glRotated(180, 0, 1, 0);
		//glScaled(.01, .01, .01);
		model_gun.Draw();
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
		if (level1Elevator) {
			if (x < -24) x = -24;
			if (x > -21 && !doorOpen) x = -21;
			if (z < -2) z = 2;
			if (z > 2) z = 2;
			if (isFirstPerson) firstPerson();
			else thirdPerson();
		}

		if (level1Passed) {
			if (x < -20 && !level1Elevator) {
				if (z > -2.5 && z < 2.5) {
					level1Elevator = true;
					glutTimerFunc(10000, doorSlideUp, 1);
					glutTimerFunc(0, doorSlideDown, 1);
				}
				else {
					x = -20;
					if (isFirstPerson) firstPerson();
					else thirdPerson();
				}
			}

		}
		if (doorOpen && x > -20) {
			glutTimerFunc(1000, doorSlideDown, 0);
			level1Elevator = false;
			level1Passed = false;
			doorOpen = false;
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





class targett {
public:
	Vector pos;
	int type;
	targett(Vector _pos, int _type) {
		pos = _pos;
		type = _type;
	}
	void draw() {
		if (type == 0) {
			glPushMatrix();
			glTranslated(pos.x, pos.y, pos.z);

			//glRotated(90,0, 0, 1);		

			glScaled(1, 1, 1);
			model_target.Draw();

			glPopMatrix();
		}
		else {
			glPushMatrix();
			glTranslated(pos.x, pos.y, pos.z);	

			glScaled(1, 1, 1);

			model_target.Draw();

			glPopMatrix();

		}
	}

	void pickUp() {
		if (getDistanceFromCenter(player.x, player.y, player.z, pos) < square(1)) {
			pos = Vector(0, -100, 0);
			numBullets += 1;
			collectbullet += 1;
			collectedBullet = true;
			displayRing = true;
		}
	}
};


class Coin {
public:
	Vector pos;
	int type;
	Coin(Vector _pos, int _type) {
		pos = _pos;
		type = _type;
	}
	void draw() {
		if (type == 0) {
			glPushMatrix();
			glTranslated(pos.x, pos.y, pos.z);
			glRotatef(rotation, 0, 1, 0);
			glRotated(90, 1, 0, 0);

			//glRotated(90,0, 0, 1);		

			glScaled(.1, .1, .1);

			model_silverCoin.Draw();

			glPopMatrix();
		}
		else {
			glPushMatrix();
			glTranslated(pos.x, pos.y, pos.z);

			glRotated(90, 0, 0, 1);
			glRotatef(rotation, 0, 1, 0);
			//glRotated(90,0, 0, 1);		

			//glScaled(.1, .1, .1);

			model_goldCoin.Draw();

			glPopMatrix();

		}
	}

	void pickUp() {
		if (getDistanceFromCenter(player.x, player.y, player.z, pos) < square(1)) {
			pos = Vector(0, -100, 0);
			numBullets += 1;
			collectcoin += 1;
			collectedCoin = true;
			displayRing = true;
		}
	}
};



targett bullet1 = targett(Vector(10, 2, -15), 0), bullet2 = targett(Vector(10, 2, 11), 0);
Coin coin1 = Coin(Vector(10, 2, -15), 0), coin2 = Coin(Vector(10, 2, 11), 0);

void playerUpdate(int x) {
	player.update();
	if (level == 2) {

	}
	
	glutTimerFunc(20, playerUpdate, 0);
}



void drawBox() {
	glEnable(GL_TEXTURE_2D);	// Enable 2D texturing

	glBindTexture(GL_TEXTURE_2D, tex_box.texture[0]);	// Bind the ground texture



	// Draw the wooden cube
	glBegin(GL_QUADS);

	// Front face

	glTexCoord2f(0.0f, 0.0f); glVertex3f(-0.5f, -0.5f, 0.5f);
	glTexCoord2f(1.0f, 0.0f); glVertex3f(0.5f, -0.5f, 0.5f);
	glTexCoord2f(1.0f, 1.0f); glVertex3f(0.5f, 0.5f, 0.5f);
	glTexCoord2f(0.0f, 1.0f); glVertex3f(-0.5f, 0.5f, 0.5f);

	// Back face
	glTexCoord2f(1.0f, 0.0f); glVertex3f(-0.5f, -0.5f, -0.5f);
	glTexCoord2f(1.0f, 1.0f); glVertex3f(-0.5f, 0.5f, -0.5f);
	glTexCoord2f(0.0f, 1.0f); glVertex3f(0.5f, 0.5f, -0.5f);
	glTexCoord2f(0.0f, 0.0f); glVertex3f(0.5f, -0.5f, -0.5f);

	// Right face
	glTexCoord2f(1.0f, 0.0f); glVertex3f(0.5f, -0.5f, 0.5f);
	glTexCoord2f(1.0f, 1.0f); glVertex3f(0.5f, 0.5f, 0.5f);
	glTexCoord2f(0.0f, 1.0f); glVertex3f(0.5f, 0.5f, -0.5f);
	glTexCoord2f(0.0f, 0.0f); glVertex3f(0.5f, -0.5f, -0.5f);

	// Left face
	glTexCoord2f(0.0f, 0.0f); glVertex3f(-0.5f, -0.5f, 0.5f);
	glTexCoord2f(1.0f, 0.0f); glVertex3f(-0.5f, -0.5f, -0.5f);
	glTexCoord2f(1.0f, 1.0f); glVertex3f(-0.5f, 0.5f, -0.5f);
	glTexCoord2f(0.0f, 1.0f); glVertex3f(-0.5f, 0.5f, 0.5f);

	// Top face
	glTexCoord2f(0.0f, 1.0f); glVertex3f(-0.5f, 0.5f, 0.5f);
	glTexCoord2f(0.0f, 0.0f); glVertex3f(0.5f, 0.5f, 0.5f);
	glTexCoord2f(1.0f, 0.0f); glVertex3f(0.5f, 0.5f, -0.5f);
	glTexCoord2f(1.0f, 1.0f); glVertex3f(-0.5f, 0.5f, -0.5f);

	// Bottom face
	glTexCoord2f(1.0f, 1.0f); glVertex3f(-0.5f, -0.5f, 0.5f);
	glTexCoord2f(0.0f, 1.0f); glVertex3f(-0.5f, -0.5f, -0.5f);
	glTexCoord2f(0.0f, 0.0f); glVertex3f(0.5f, -0.5f, -0.5f);
	glTexCoord2f(1.0f, 0.0f); glVertex3f(0.5f, -0.5f, 0.5f);

	glEnd();

	glDisable(GL_TEXTURE_2D);   // Disable texturing after drawing the cube

};
void drawElevator() {

	double l = 5, w = 5, h = 6;

	glPushMatrix();

	//	glDisable(GL_LIGHTING);

	glColor3f(1, 1, 1);
	glTranslated(-22.5, 0, 0);

	glEnable(GL_TEXTURE_2D);

	if (level == 1) {
		glBindTexture(GL_TEXTURE_2D, doorT.texture[0]);
	}
	else {
		glBindTexture(GL_TEXTURE_2D, doorTex2.texture[0]);
	}

	glPushMatrix();
	glColor3f(1, 1, 1);
	glBegin(GL_QUADS);
	glNormal3f(0, 0, 1);
	glTexCoord2f(0, 0);
	glVertex3f(l / 2, 0, -w / 2);
	glTexCoord2f(1, 0);
	glVertex3f(l / 2, h, -w / 2);
	glTexCoord2f(1, 1);
	glVertex3f(-l / 2, h, -w / 2);
	glTexCoord2f(0, 1);
	glVertex3f(-l / 2, 0, -w / 2);
	glEnd();
	glPopMatrix();

	if (level == 1) {
		glBindTexture(GL_TEXTURE_2D, doorT.texture[0]);
	}
	else {
		glBindTexture(GL_TEXTURE_2D, doorTex2.texture[0]);
	}

	glPushMatrix();
	glColor3f(.8, .5, .2);

	glColor3f(1, 1, 1);
	glBegin(GL_QUADS);
	glNormal3f(0, 0, 1);
	glTexCoord2f(0, 0);
	glVertex3f(l / 2, 0, w / 2);
	glTexCoord2f(1, 0);
	glVertex3f(l / 2, h, w / 2);
	glTexCoord2f(1, 1);
	glVertex3f(-l / 2, h, w / 2);
	glTexCoord2f(0, 1);
	glVertex3f(-l / 2, 0, w / 2);
	glEnd();
	glPopMatrix();

	if (level == 1) {
		glBindTexture(GL_TEXTURE_2D, doorT.texture[0]);
	}
	else {
		glBindTexture(GL_TEXTURE_2D, doorTex2.texture[0]);
	}

	glPushMatrix();

	glColor3f(1, 1, 1);
	glBegin(GL_QUADS);
	glNormal3f(1, 0, 0);
	glTexCoord2f(0, 0);
	glVertex3f(-l / 2, 0, w / 2);
	glTexCoord2f(1, 0);
	glVertex3f(-l / 2, h, w / 2);
	glTexCoord2f(1, 1);
	glVertex3f(-l / 2, h, -w / 2);
	glTexCoord2f(0, 1);
	glVertex3f(-l / 2, 0, -w / 2);
	glEnd();
	glPopMatrix();

	if (level == 1) {
		glBindTexture(GL_TEXTURE_2D, doorT.texture[0]);
	}
	else {
		glBindTexture(GL_TEXTURE_2D, doorTex2.texture[0]);
	}

	glPushMatrix();

	glColor3f(1, 1, 1);
	glBegin(GL_QUADS);
	glNormal3f(1, 0, 0);
	glTexCoord2f(0, 0);
	glVertex3f(l / 2, h, w / 2);
	glTexCoord2f(1, 0);
	glVertex3f(-l / 2, h, w / 2);
	glTexCoord2f(1, 1);
	glVertex3f(-l / 2, h, -w / 2);
	glTexCoord2f(0, 1);
	glVertex3f(l / 2, h, -w / 2);
	glEnd();
	glPopMatrix();


	if (level == 1) {
		glBindTexture(GL_TEXTURE_2D, doorT.texture[0]);
	}
	else {
		glBindTexture(GL_TEXTURE_2D, doorTex2.texture[0]);
	}

	glPushMatrix();

	glColor3f(1, 1, 1);
	glBegin(GL_QUADS);
	glNormal3f(1, 0, 0);
	glTexCoord2f(0, 0);
	glVertex3f(l / 2, 0, w / 2);
	glTexCoord2f(1, 0);
	glVertex3f(-l / 2, 0, w / 2);
	glTexCoord2f(1, 1);
	glVertex3f(-l / 2, 0, -w / 2);
	glTexCoord2f(0, 1);
	glVertex3f(l / 2, 0, -w / 2);
	glEnd();
	glPopMatrix();
	//	glEnable(GL_LIGHTING);	// Enable lighting again for other entites coming throung the pipeline.
	glColor3f(1, 1, 1);	// Set material back to white instead of grey used for the ground texture.
	//glDisable(GL_TEXTURE_2D);

	glPopMatrix();
}



void LoadAssets()
{
	// Loading Model files
	model_display.Load("Models/display/scifi_display_3DS.3DS");
	model_terror.Load("Models/torremoba/torremoba3ds.3DS");
	model_1.Load("Models/Jeep/uploads_files_1978009_Aston+Martin+DB4+GT+Zagato.3DS");
	model_vending.Load("Models/Bitcoin_metal_coin.3ds");
	model_goldCoin.Load("Models/gold/gold.3DS");
	model_silverCoin.Load("Models/silver/Coin1.3DS");
	model_key.Load("Models/Key_B_02.3ds/Key_B_02.3DS");
	model_target.Load("Models/house/gta.3ds");
	model_bullet.Load("Models/Bullet.3ds");
	model_icecube.Load("Models/ice cubes/ICECO.3ds");
	model_snowman.Load("Models/Snowman.3DS");
	//moon.Load("Models/Moon.3DS");


	// Loading texture files
	tex_ground.Load("Textures/sand.bmp");
	wallTex.Load("Textures/wall.bmp");
	boarderWall.Load("Textures/wall7.bmp");
	doorTex1.Load("Textures/door.bmp");
	goldTex.Load("Textures/gold.bmp");
	silverTex.Load("Textures/silver.bmp");
	elevatorTex.Load("Textures/elevator.bmp");
	slider.Load("Textures/slider.bmp");
	red.Load("Textures/red.bmp");
	portalTex.Load("Textures/portal.bmp");
	leve12Ground.Load("Textures/wall7.bmp");
	level2Wall.Load("Textures/wall6.bmp");
	tex_box.Load("Textures/wood.bmp");
	doorT.Load("Textures/doortex.bmp");
	snowGround.Load("Textures/snowGround.bmp");
	tex_icecube.Load("Textures/crackedice.bmp");
	doorTex2.Load("Textures/elevatortex.bmp");


	loadBMP(&tex, "Textures/blu-sky-3.bmp", true);
	//loadBMP(&tex1, "Models/ice cubes/tcom_ice.bmp", true);
}


void updatee() {
	// Update logic, such as handling user input, updating animation variables, etc.
	rotation += 0.001; // or any other value depending on the desired rotation speed
	printf("nn%d", realtime);
	if (scaleTarget >= 0.15)
		scaleTarget -= 0.001;
	else
		scaleTarget += 0.001;
}

void RenderGround()
{
	//	glDisable(GL_LIGHTING);	// Disable lighting 

	glColor3f(0.6, 0.6, 0.6);	// Dim the ground texture a bit

	glEnable(GL_TEXTURE_2D);	// Enable 2D texturing

	if (level == 1) glBindTexture(GL_TEXTURE_2D, tex_ground.texture[0]);	// Bind the ground texture
	else glBindTexture(GL_TEXTURE_2D, tex_icecube.texture[0]);
	glPushMatrix();
	glBegin(GL_QUADS);
	glNormal3f(0, 1, 0);	// Set quad normal direction.
	glTexCoord2f(0, 0);		// Set tex coordinates ( Using (0,0) -> (5,5) with texture wrapping set to GL_REPEAT to simulate the ground repeated grass texture).
	glVertex3f(-20, 0, -20);
	glTexCoord2f(5, 0);
	glVertex3f(20, 0, -20);
	glTexCoord2f(5, 5);
	glVertex3f(20, 0, 20);
	glTexCoord2f(0, 5);
	glVertex3f(-20, 0, 20);
	glEnd();
	glPopMatrix();

	//glEnable(GL_LIGHTING);	// Enable lighting again for other entites coming throung the pipeline.

	glColor3f(1, 1, 1);	// Set material back to white instead of grey used for the ground texture.
}
void setUpFirstLevel() {
	/*player.portal1.update(8, 0, 17.8);
	player.portal2.update(18, 0, 10);*/

	// Draw Ground
	RenderGround();
	//obstacles
	glPushMatrix();
	glTranslatef(8, 0, 5);
	glScalef(2.0f, 5.0f, 2.0f);
	glRotatef(rotation, 0, 1, 0);
	drawBox();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(3, 0, -4);
	glScalef(2.0f, 5.0f, 2.0f);
	glRotatef(rotation, 0, 1, 0);
	drawBox();
	glPopMatrix();

	glPushMatrix();
	glTranslatef(-10, 0, -10);
	glScalef(2.0f, 5.0f, 2.0f);
	glRotatef(rotation, 0, 1, 0);
	drawBox();
	glPopMatrix();


	//target
	glPushMatrix();
	glTranslatef(0, 0.5, 0);
	glScaled(1, 1,1);
	glRotatef(90, 0, 1, 0);
	if (bulletHitTarget) {
		glTranslatef(0, -8, 0);
		glRotatef(-90, 1, 0, 0);

	}
	model_target.Draw();
	glPopMatrix();


	bullet1.draw();
	bullet1.pickUp();
	bullet2.draw();
	bullet2.pickUp();

	



	gameReady = true;
}

void refresh(int) { // 100 frames per second
	glutPostRedisplay();
	glutTimerFunc(20, refresh, 0);
}

void setUpSecondLevel() {




	coin1.draw();
	coin1.pickUp();
	coin2.draw();
	coin2.pickUp();




	RenderGround();

	glPushMatrix();
	glEnable(GL_TEXTURE_2D);
	glTranslatef(8, 0, 5);
	glScalef(0.07f, 0.07f, 0.07f);
	glRotatef(rotation, 0, 1, 0);
	model_icecube.Draw();
	glDisable(GL_TEXTURE_2D);
	glPopMatrix();

	glPushMatrix();
	glEnable(GL_TEXTURE_2D);
	glTranslatef(3, 0, -4);
	glScalef(0.07f, 0.07f, 0.07f);
	glRotatef(rotation, 0, 1, 0);
	model_icecube.Draw();
	glDisable(GL_TEXTURE_2D);
	glPopMatrix();

	glPushMatrix();
	glEnable(GL_TEXTURE_2D);
	glTranslatef(-10, 0, -10);
	glScalef(0.07f, 0.07f, 0.07f);
	glRotatef(rotation, 0, 1, 0);
	model_icecube.Draw();
	glDisable(GL_TEXTURE_2D);
	glPopMatrix();

	if (win == 1) {
		glPushMatrix();
		glTranslatef(0, 0, 0);
		glScaled(0.5, 0.5, 0.5);
		glRotated(90, 0, 1, 0);
		glRotatef(-90, 1, 0, 0);
		glTranslatef(0, 0, 2);
		model_snowman.Draw();
		glPopMatrix();
	}
	else {
		//target
		glPushMatrix();
		glTranslatef(0, 0, 0);
		glScaled(0.5, 0.5, 0.5);
		glRotated(90, 0, 1, 0);
		glRotatef(rotation, 0, 1, 0);
		model_snowman.Draw();
		glPopMatrix();
	}
	gameReady = true;
}

//void so(int) {
//	sndPlaySound(TEXT("background.wav"), SND_ASYNC | SND_LOOP);
//
//}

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
	case 'n':
		level1Passed = true;
		glutTimerFunc(0, doorSlideUp, 0);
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

void SpecialUp(int key, int x, int y) {
	float a = 2.0;

	switch (key) {
	case GLUT_KEY_UP:
		player.front = false;
		break;
	case GLUT_KEY_DOWN:
		player.back = false;
		break;
	case GLUT_KEY_LEFT:
		player.left = false;
		break;
	case GLUT_KEY_RIGHT:
		player.right = false;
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




//=======================================================================
// Render Ground Function
//=======================================================================


//=======================================================================
// Display Function
//=======================================================================

bool ending = false;
float calculateIntensity(float time) {
	// Example: Use a sine function to create a cyclic variation in intensity
	return 5.0f * std::sin(time * 0.1f);
}
void sunlight(float intensity) {
	glEnable(GL_DEPTH_TEST);
	glEnable(GL_LIGHTING);
	glEnable(GL_LIGHT0);

	GLfloat light_position[] = { 0.0, 0.0, 5.0, 1.0 };
	GLfloat sunlight_color[] = { 5.0, 5.0, 4.0, 1.0 }; // Warm sunlight color

	// Adjust the intensity by scaling the diffuse color
	for (int i = 0; i < 3; ++i) {
		sunlight_color[i] += intensity;
		//printf("nnnn%d", sunlight_color[2]);
		// Ensure the color components are within the valid range (0.0 to 1.0)
		//sunlight_color[i] = std::fmax(0.0f, std::fmin(1.0f, sunlight_color[i]));
	}

	glLightfv(GL_LIGHT0, GL_POSITION, light_position);
	glLightfv(GL_LIGHT0, GL_DIFFUSE, sunlight_color);
}

void moonlight() {
	glEnable(GL_DEPTH_TEST);
	glEnable(GL_LIGHTING);
	glEnable(GL_LIGHT0);

	//GLfloat light_position[] = { 0.0, 0.0, 10.0, 1.0 };
	//GLfloat moonlight_color[] = { 0.8, 0.8, 1.0, 1.0 }; // Cool moonlight color

	//glLightfv(GL_LIGHT0, GL_POSITION, light_position);
	//glLightfv(GL_LIGHT0, GL_DIFFUSE, moonlight_color);
	// Circular motion for light position
	GLfloat radius = 10.0;
	GLfloat angular_speed = 0.1;
	GLfloat light_x = radius * cos(angular_speed * realtime);
	GLfloat light_y = radius * sin(angular_speed * realtime);
	GLfloat light_position[] = { light_x, light_y, 10.0, 1.0 };

	GLfloat moonlight_color[] = { 0.8, 0.8, 1.0, 1.0 }; // Cool moonlight color

	glLightfv(GL_LIGHT0, GL_POSITION, light_position);
	glLightfv(GL_LIGHT0, GL_DIFFUSE, moonlight_color);

	//// Render the 3D model
	//glPushMatrix();
	//glTranslatef(light_x, light_y, 10.0);
	//moon.Draw();
	//glPopMatrix();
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


	//glColor3f(1.0f, 0.0f, 0.0f); // Set text color to white

	//float x = 10.0f;  // X-coordinate
	//float y = glutGet(GLUT_WINDOW_HEIGHT) - 30.0f;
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

	// Your OpenGL rendering code goes here
	// ...

	if ((realtime == 0 || ((numBullets == 0 && collectbullet == 2) || (numBullets == 0 && collectcoin == 2))) && last == 0) {
		lose = true;
		sndPlaySound(TEXT("lose.wav"), SND_ASYNC);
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

	//if (bullet1hit && bullet2hit && bullet3hit) {
	//	printf("in sound");
	//	sndPlaySound(TEXT("win.wav"), SND_ASYNC);
	//}

	//if (win && !ending) {
	//	ending = true;
	//	glutTimerFunc(5000, exit, 0);
	//}



	setupCamera();
	//setupLights();
	//GLfloat lightIntensity[] = { 0.7, 0.7, 0.7, 1.0f };
	//GLfloat lightPosition[] = { 0.0f, 100.0f, 0.0f, 0.0f };
	//glLightfv(GL_LIGHT0, GL_POSITION, lightPosition);
	//glLightfv(GL_LIGHT0, GL_AMBIENT, lightIntensity);



	//GLfloat lightIntensity[] = { 0.7, 0.7, 0.7, 1.0f };
	//GLfloat lightPosition[] = { 0.0f, 100.0f, 0.0f, 0.0f };
	//glLightfv(GL_LIGHT0, GL_POSITION, lightPosition);
	//glLightfv(GL_LIGHT0, GL_AMBIENT, lightIntensity);
	//glEnable(GL_TEXTURE_2D);

	//sky box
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

	//drawTargets();
	//wall.draw();
	player.draw();
	door.draw();

	if (level != 1) {
		setUpSecondLevel();
	}


	//cout << " Width " << glutGet(GLUT_SCREEN_WIDTH) << " Hight " << glutGet(GLUT_SCREEN_HEIGHT) << endl;


	drawElevator();
	if (!level1Passed && level != 2) {
		if (abs(player.x + 18) < 2 && abs(player.z - 17) < 2) {
			level1Passed = true;
			glutTimerFunc(0, doorSlideUp, 0);
		}
	}

	if (bulletHitTarget && level != 2 && !level1Passed) {

		glPushMatrix();
		glTranslated(-18, 1, 17);
		glRotated(90, 0, 0, 1);
		glScaled(.15, .15, .15);
		model_key.Draw();
		glPopMatrix();
	}

	glDisable(GL_TEXTURE_2D);
	glMatrixMode(GL_PROJECTION);
	glLoadIdentity();
	glOrtho(0, 1920, 0, 1080, -1, 1);
	glMatrixMode(GL_MODELVIEW);
	glLoadIdentity();

	vector<char> message;
	glColor3f(1, 1, 1);
	//addText(30, 850, GLUT_BITMAP_TIMES_ROMAN_24, message);



	for (int i = 0; i < 11; i++) {
		message.push_back("Bullets "[i]);
	}
	if (numBullets == -1) {
		numBullets++;
		message.push_back(48 + numBullets); //silver
		numBullets--;
	}
	else {
		message.push_back(48 + numBullets); //silver
	}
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
	// Assuming realtime is an integer
	if (realtime < 100) {
		message.push_back('0' + realtime / 10); // Convert tens digit
		message.push_back('0' + realtime % 10); // Convert ones digit
	}
	else {
		message.push_back('0' + realtime / 100); // Convert hundreds digit
		message.push_back('0' + (realtime % 100) / 10); // Convert tens digit
		message.push_back('0' + realtime % 10); // Convert ones digit
	}


	addText(30, 1030, GLUT_BITMAP_TIMES_ROMAN_24, message);


	glEnable(GL_TEXTURE_2D);

	glutSwapBuffers();


	printf("" + win);


	glFlush();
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
	//setUpFirstLevel();


	glutKeyboardFunc(Keyboard);
	glutKeyboardUpFunc(keyUp);
	glutSpecialFunc(Special);
	glutSpecialUpFunc(SpecialUp);
	glEnable(GL_DEPTH_TEST);
	//glEnable(GL_LIGHTING);
	//glEnable(GL_LIGHT0);
	//glEnable(GL_LIGHT1);
	//glEnable(GL_LIGHT2);
	glEnable(GL_NORMALIZE);
	glEnable(GL_COLOR_MATERIAL);

	glShadeModel(GL_SMOOTH);

	glEnable(GL_DEPTH_TEST);
	glDepthFunc(GL_LEQUAL);
	glutWarpPointer(1919 / 2, 1079 / 2);
	sndPlaySound(TEXT("background.wav"), SND_ASYNC | SND_LOOP);

	glutMainLoop();
}